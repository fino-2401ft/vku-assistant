#!/bin/bash
# One-time move of /opt/vku/.env into SSM Parameter Store.
# Run on the EC2 instance (as root) while the vku-config stack has AllowImport=true:
#   bash /opt/vku/import-env-to-ssm.sh            # show what would be written
#   bash /opt/vku/import-env-to-ssm.sh --apply    # write the parameters
set -euo pipefail

ENV_FILE=${ENV_FILE:-/opt/vku/.env}
PREFIX=${SSM_PREFIX:-/vku-assistant/prod}
REGION=${AWS_REGION:-ap-southeast-1}
# Names that hold secrets are stored encrypted (SecureString, AWS managed KMS key).
SECRET_RE='(SECRET|PASSWORD|TOKEN|API_KEY|PRIVATE_KEY)$'

APPLY=false
[ "${1:-}" = "--apply" ] && APPLY=true

count=0
while IFS= read -r line || [ -n "$line" ]; do
  line="${line%$'\r'}"
  case "$line" in ''|'#'*) continue ;; esac
  name="${line%%=*}"
  value="${line#*=}"
  name="$(echo "$name" | xargs)"
  # Strip one pair of surrounding quotes.
  if [[ "$value" =~ ^\"(.*)\"$ ]] || [[ "$value" =~ ^\'(.*)\'$ ]]; then value="${BASH_REMATCH[1]}"; fi
  if [ -z "$value" ]; then
    echo "skip  $name (empty: the API default is used)"
    continue
  fi
  type=String
  [[ "$name" =~ $SECRET_RE ]] && type=SecureString
  shown="$value"
  [ "$type" = SecureString ] && shown="********"
  echo "$type  $PREFIX/$name = $shown"
  if $APPLY; then
    aws ssm put-parameter --region "$REGION" --name "$PREFIX/$name" --type "$type" \
      --value "$value" --overwrite >/dev/null
  fi
  count=$((count + 1))
done < "$ENV_FILE"

if $APPLY; then
  echo "Wrote $count parameters under $PREFIX/."
else
  echo "Dry run: $count parameters. Run again with --apply to write them."
fi
