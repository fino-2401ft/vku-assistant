#!/usr/bin/env bash
# Turns on backups for resources created before CloudFormation was used.
# Run once in AWS CloudShell (ap-southeast-1):  bash enable-backups.sh
set -euo pipefail

REGION=${REGION:-ap-southeast-1}
TABLE=${TABLE:-vku-assistant-messages}
BUCKET=${BUCKET:-vku-assistant-team1-2026}

echo "== DynamoDB point-in-time recovery (restore to any second of the last 35 days)"
aws dynamodb update-continuous-backups --region "$REGION" --table-name "$TABLE" \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true \
  --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription.PointInTimeRecoveryStatus' --output text

echo "== S3 versioning (deleted or overwritten objects can be restored)"
aws s3api put-bucket-versioning --region "$REGION" --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled
aws s3api get-bucket-versioning --region "$REGION" --bucket "$BUCKET" --query Status --output text

echo "== S3 lifecycle: delete old versions after 30 days so storage does not grow forever"
if aws s3api get-bucket-lifecycle-configuration --region "$REGION" --bucket "$BUCKET" >/dev/null 2>&1; then
  echo "The bucket already has lifecycle rules; not replacing them. Add the old-version rule by hand."
else
  aws s3api put-bucket-lifecycle-configuration --region "$REGION" --bucket "$BUCKET" \
    --lifecycle-configuration '{"Rules":[{"ID":"expire-old-versions","Status":"Enabled","Filter":{},"NoncurrentVersionExpiration":{"NoncurrentDays":30},"AbortIncompleteMultipartUpload":{"DaysAfterInitiation":7}}]}'
  echo "Rule expire-old-versions added."
fi
