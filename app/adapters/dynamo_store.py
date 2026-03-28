from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

from app.settings import Settings

def _to_ddb(obj: Any) -> Any:
    """Converting floats to Decimal recursively for DynamoDB compatibility."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_ddb(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_ddb(v) for v in obj]
    return obj

def _from_ddb(obj: Any) -> Any:
    """Converting Decimal to float recursively for JSON responses."""
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {k: _from_ddb(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_ddb(v) for v in obj]
    return obj

@dataclass
class DynamoStore:
    settings: Settings

    def __post_init__(self) -> None:
        self._client = boto3.client(
            "dynamodb",
            endpoint_url=self.settings.aws_endpoint_url,
            region_name=self.settings.aws_region,
            aws_access_key_id=self.settings.aws_access_key_id,
            aws_secret_access_key=self.settings.aws_secret_access_key,
        )

        self._ddb = boto3.resource(
            "dynamodb",
            endpoint_url=self.settings.aws_endpoint_url,
            region_name=self.settings.aws_region,
            aws_access_key_id=self.settings.aws_access_key_id,
            aws_secret_access_key=self.settings.aws_secret_access_key,
        )
        self._table = self._ddb.Table(self.settings.ddb_table)
    
    @property
    def table_name(self) -> str:
        return self.settings.ddb_table
    
    def ensure_table_exists(self) -> None:
        try:
            self._client.describe_table(TableName=self.table_name)
            return
        except self._client.exceptions.ResourceNotFoundException:
            pass

        self._client.create_table(
            TableName=self.table_name,
            AttributeDefinitions=[{"AttributeName": "job_id", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "job_id", "KeyType": "HASH"}],
            BillingMode="PAY_PER_REQUEST",
        )

        # Wait until ACTIVE (LocalStack is usually immediate, AWS might not be)
        waiter = self._client.get_waiter("table_exists")
        waiter.wait(TableName=self.table_name)

    def put_job(self, item: Dict[str, Any]) -> None:
        self.ensure_table_exists()
        self._table.put_item(Item=_to_ddb(item))

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        self.ensure_table_exists()
        resp = self._table.get_item(Key={"job_id": job_id})
        item = resp.get("Item")
        return _from_ddb(item) if item else None

    def ping(self) -> Dict[str, Any]:
        self.ensure_table_exists()
        desc = self._client.describe_table(TableName=self.table_name)
        status = desc["Table"]["TableStatus"]
        return {"table": self.table_name, "status": status}