from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class BacktestRequest(BaseModel):
    symbol: str = Field(..., examples=["2330.TW"])
    start_date: str = Field(..., examples=["2020-01-01"])
    end_date: str = Field(..., examples=["2024-12-31"])
    initial_cash: float = 100_000.0
    strategy: str = "buy_and_hold"
    seed: Optional[int] = None

class BacktestMetrics(BaseModel):
    sharpe: float
    max_drawdown: float
    cagr: float

class BacktestCreated(BaseModel):
    job_id: str
    status: str
    result_s3_uri: str
    metrics: BacktestMetrics
    created_at: str

class JobRecord(BaseModel):
    job_id: str
    creatd_at: str
    status: str
    request: Dict[str, Any]
    result_key: str
    metrics: Dict[str, Any]