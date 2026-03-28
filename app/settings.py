from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """
    Works both:
    - on host (LocalStack at http://localhost:4566)
    - in docker-compose (LocalStack at http://localstack:4566)
    """
    model_config = SettingsConfigDict(case_sensitive=False)

    aws_endpoint_url: str = "http://localhost:4566"
    aws_region: str = "ap-east-2"
    aws_access_key_id: str = "test"
    aws_secret_access_key: str = "test"

    s3_bucket: str = "backtest-results"
    ddb_table: str = "backtest-jobs"

    log_level: str = "INFO"
#settings = Settings()