from fastapi import FastAPI
from uuid import uuid4
from datetime import datetime

app = FastAPI(title="Fin Backtester API", version="0.1.0")

@app.get("/healthz")
def healthz():
    return {"ok": True}

@app.post("/backtests")
def create_backtest(req: dict):
    job_id = str(uuid4())
    # For now: I will fake a result
    result = {
        "job_id": job_id,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "status": "completed",
        "metrics": {"sharpe": 1.23, "max_drawdown": -0.07}
    }
    # TO-DO Next: write metadata to DynamoDB + result JSON to S3 (LocalStack)
    return result