from __future__ import annotations

import logging
import random
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response

from app.settings import Settings
from app.adapters.s3_store import S3Store
from app.adapters.dynamo_store import DynamoStore
from app.domain.model import BacktestRequest, BacktestCreated, BacktestMetrics

def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def _fake_backtest(request: BacktestRequest) -> tuple[BacktestMetrics, dict]:
    """
    Lightweight fake backtest:
    - deterministic if seed provided
    - returns plausible metrics
    """
    rng = random.Random(request.seed)

    sharpe = round(rng.uniform(0.2, 2.2), 3)
    max_drawdown = round(rng.uniform(0.02, 0.35), 3)
    cagr = round(rng.uniform(-0.05, 0.35), 3)

    equity = []
    value = request.initial_cash
    for _ in range(60):
        value *= 1 + rng.uniform(-0.02, 0.02)
        equity.append(round(value, 2))
    
    metrics = BacktestMetrics(sharpe=sharpe, max_drawdown=max_drawdown, cagr=cagr)
    results = {
        "request": request.model_dump(),
        "metrics": metrics.model_dump(),
        "equity_curve": equity,
    }
    return metrics, results

def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    logger = logging.getLogger("fin-backtester-api")

    app = FastAPI(title="Fin Backtester API", version="0.2.0")

    app.state.settings = settings
    app.state.s3_store = S3Store(settings)
    app.state.ddb_store = DynamoStore(settings)

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    
    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    @app.get("/readyz")
    def readyz(request: Request):
        s3: S3Store = request.app.state.s3_store
        ddb: DynamoStore = request.app.state.ddb_store
        try:
            s3_info = s3.ping()
            ddb_info = ddb.ping()
        except Exception as ex:
            raise HTTPException(status_code=503, detail={"ok": False, "error": str(ex)})
        return {"ok": True, "s3": s3_info, "dynamodb": ddb_info}

    @app.post("/backtests", response_model=BacktestCreated)
    def create_backtest(req: BacktestRequest, request: Request):
        s3: S3Store = request.app.state.s3_store
        ddb: DynamoStore = request.app.state.ddb_store

        job_id = str(uuid4())
        created_at = _utc_now_iso()
        status = "completed"

        metrics, result_payload = _fake_backtest(req)

        result_key = f"results/{job_id}.json"
        result_s3_uri = s3.put_json(result_key, {
            "job_id": job_id,
            "created_at": created_at,
            "status": status,
            **result_payload,
        })

        job_item = {
            "job_id": job_id,
            "created_at": created_at,
            "status": status,
            "request": req.model_dump(),
            "result_key": result_key,
            "metrics": metrics.model_dump(),
        }
        ddb.put_job(job_item)

        return BacktestCreated(
            job_id=job_id,
            status=status,
            result_s3_uri=result_s3_uri,
            metrics=metrics,
            created_at=created_at,
        )

    @app.get("/backtests/{job_id}")
    def get_backtest(job_id: str, request: Request):
        ddb: DynamoStore = request.app.state.ddb
        item = ddb.get_job(job_id)
        if not item:
            raise HTTPException(status_code=404, detail={"error": "job not found", "job_id": job_id})
        return item

    @app.get("/backtests/{job_id}/result")
    def get_backtest_result(job_id: str, request: Request):
        ddb: DynamoStore = request.app.state.ddb
        s3: S3Store = request.app.state.s3

        item = ddb.get_job(job_id)
        if not item:
            raise HTTPException(status_code=404, detail={"error": "job not found", "job_id": job_id})
        
        key = item["result_key"]
        payload = s3.get_json(key)
        return payload
    return app

app = create_app()