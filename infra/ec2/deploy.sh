#!/bin/bash
# Called by GitHub Actions through SSM Run Command:  /opt/vku/deploy.sh <image-tag>
# Expects /opt/vku/deploy.env with: AWS_REGION, ECR_REGISTRY, ECR_REPO, S3_BUCKET, API_DOMAIN
set -euo pipefail

TAG="${1:?usage: deploy.sh <image-tag>}"
cd /opt/vku
source ./deploy.env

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
