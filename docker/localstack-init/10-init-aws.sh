#!/usr/bin/env bash
set -euo pipefail

# LocalStack init hooks run inside the container
export AWS_ACCESS_KEY_ID="${AWS_ACCESS_KEY_ID:-test}"
export AWS_SECRET_ACCESS_KEY="${AWS_SECRET_ACCESS_KEY:-test}"
export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-us-east-1}"

BUCKET="${S3_BUCKET:-backtest-results}"
TABLE="${DDB_TABLE:-backtest-jobs}"

echo "[localstack-init] Creating S3 bucket: ${BUCKET}"
awslocal s3 mb "s3://${BUCKET}" || true

echo "[localstack-init] Creating DynamoDB table: ${TABLE}"
awslocal dynamodb create-table \
  --table-name "${TABLE}" \
  --attribute-definitions AttributeName=job_id,AttributeType=S \
  --key-schema AttributeName=job_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region "${AWS_DEFAULT_REGION}" || true

echo "[localstack-init] Done."