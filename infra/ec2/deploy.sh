#!/bin/bash
# Called by GitHub Actions through SSM Run Command:  /opt/vku/deploy.sh <image-tag | current>
# "current" redeploys the running image, e.g. to apply a configuration change.
# Expects /opt/vku/deploy.env with: AWS_REGION, ECR_REGISTRY, ECR_REPO, S3_BUCKET, API_DOMAIN
# (optional SSM_PREFIX). CI copies the latest version of this script from S3 before running it.
set -euo pipefail

TAG="${1:?usage: deploy.sh <image-tag | current>}"
cd /opt/vku
source ./deploy.env
SSM_PREFIX="${SSM_PREFIX:-/vku-assistant/prod}"

if [ "$TAG" = "current" ]; then
  TAG=$(grep '^API_TAG=' .env.deploy | cut -d= -f2-)
  : "${TAG:?no API_TAG in .env.deploy}"
  echo "Redeploying the current image ${TAG}"
fi

# API settings come from SSM Parameter Store (one parameter per variable).
# If the path is empty (not migrated yet), the existing .env is kept.
aws ssm get-parameters-by-path --path "${SSM_PREFIX}/" --recursive --with-decryption \
  --region "$AWS_REGION" --query 'Parameters[].[Name,Value]' --output text > .env.ssm
if [ -s .env.ssm ]; then
  while IFS=$'\t' read -r name value; do
    printf '%s=%s\n' "${name##*/}" "$value"
  done < .env.ssm > .env.new
  rm -f .env.ssm
  [ -f .env ] && cp .env .env.bak
  install -m 600 .env.new .env && rm -f .env.new
  echo "Wrote .env from ${SSM_PREFIX}/ ($(wc -l < .env) settings)"
else
  rm -f .env.ssm
  echo "No parameters under ${SSM_PREFIX}/; keeping the existing .env"
fi

# Sync compose/nginx files uploaded by CI
aws s3 cp "s3://${S3_BUCKET}/deploy/infra/docker-compose.yml" ./docker-compose.yml --region "$AWS_REGION"
aws s3 cp "s3://${S3_BUCKET}/deploy/infra/nginx/default.conf.template" ./nginx/default.conf.template --region "$AWS_REGION"

aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "$ECR_REGISTRY"

cat > .env.deploy <<EOF
API_IMAGE=${ECR_REGISTRY}/${ECR_REPO}
API_TAG=${TAG}
API_DOMAIN=${API_DOMAIN}
EOF

docker compose --env-file .env.deploy pull api
docker compose --env-file .env.deploy up -d
docker image prune -f
echo "Deployed ${TAG}"
