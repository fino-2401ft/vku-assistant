#!/bin/bash
# One-time EC2 bootstrap (Ubuntu 24.04). Run as root via SSM Session Manager:
#   sudo API_DOMAIN=vku-api.duckdns.org CERT_EMAIL=you@example.com bash setup.sh
set -euo pipefail

: "${API_DOMAIN:?set API_DOMAIN}"
: "${CERT_EMAIL:?set CERT_EMAIL}"

apt-get update
apt-get install -y ca-certificates curl unzip certbot

# Docker Engine + compose plugin
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
systemctl enable --now docker

# AWS CLI v2
if ! command -v aws >/dev/null; then
  ARCH=$(uname -m)
  curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-${ARCH}.zip" -o /tmp/awscli.zip
  unzip -q /tmp/awscli.zip -d /tmp && /tmp/aws/install
fi

mkdir -p /opt/vku/nginx

# TLS certificate (standalone: port 80 must be free; nginx is stopped during renewals)
certbot certonly --standalone --non-interactive --agree-tos -m "$CERT_EMAIL" -d "$API_DOMAIN" \
  --pre-hook "docker stop vku-nginx || true" \
  --post-hook "docker start vku-nginx || true"

echo "Done. Next: create /opt/vku/deploy.env, put the API settings in SSM Parameter Store"
echo "(/vku-assistant/prod/<NAME>, see infra/aws/config.yml), then run the GitHub workflow."
echo "Pull models once the stack is up:"
echo "  docker exec vku-ollama ollama pull qwen2.5:3b && docker exec vku-ollama ollama pull nomic-embed-text"
