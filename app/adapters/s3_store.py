from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from app.settings import Settings

@dataclass
class S3Store:
    settings: Settings

    def __post_init__(self) -> None:
        # LocalStack is happiest with path-style addressing.
        cfg = Config(
            retries={"max_attempts": 3, "mode": "standard"},
            s3={"addressing_style": "path"},
        )

        self._s3 = boto3.client(
            "s3",
            endpoint_url=self.settings.aws_endpoint_url,
            region_name=self.settings.aws_region,
            aws_access_key_id=self.settings.aws_access_key_id,
            aws_secret_access_key=self.settings.aws_secret_access_key,
            config=cfg,
        )
    
    @property
    def bucket(self) -> str:
        return self.settings.s3_bucket
    
    def ensure_bucket_exists(self) -> None:
        try:
            self._s3.head_bucket(Bucket=self.bucket)
            return
        except ClientError:
            pass

        # Create bucket (AWS requires LocationConstraint outside ap-east-2)
        if self.settings.aws_region == "ap-east-2":
            self._s3.create_bucket(Bucket=self.bucket)
        else:
            self._s3.create_bucket(
                Bucket=self.bucket,
                CreateBucketConfiguration={"LocationConstraint": self.settings.aws_region},
            )

    def put_json(self, key: str, payload: Dict[str, Any]) -> str:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._s3.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=body,
            ContentType="application/json; charset=utf-8",
        )
        return f"s3://{self.bucket}/{key}"
    
    def get_json(self, key: str) -> Dict[str, Any]:
        resp = self._s3.get_object(Bucket=self.bucket, Key=key)
        raw = resp["Body"].read().decode("utf-8")
        return json.loads(raw)
    
    def ping(self) -> Dict[str, Any]:
        """
        Read/write check:
        - ensure bucket exists
        - put + get + delete a tiny object
        """
        self.ensure_bucket_exists()
        key = "__readyz__/ping.json"
        payload = {"ok": True}
        self.put_json(key, payload)
        got = self.get_json(key)
        # best effort cleanup
        self._s3.delete_object(Bucket=self.bucket, Key=key)
        return {"bucket": self.bucket, "roundtrip": got}
