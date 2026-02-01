from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    aws_endpoint_url: str = "http://localhost:4566"
    aws_region: str = "us-east-1"
    s3_bucket: str = "backtest-results"
    ddb_table: str = "backtest-jobs"

settings = Settings()