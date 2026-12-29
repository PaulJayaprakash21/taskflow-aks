#!/usr/bin/env bash
# Puts the Terraform outputs into the k8s files. Run once after terraform apply.
set -euo pipefail
cd "$(dirname "$0")/.."

for pair in ACR_NAME:acr_name APP_CLIENT_ID:app_client_id KEY_VAULT_NAME:key_vault_name \
            TENANT_ID:tenant_id TABLE_ENDPOINT:table_endpoint; do
  value=$(terraform -chdir=infra output -raw "${pair#*:}")
  sed -i.bak "s|<${pair%%:*}>|$value|g" k8s/*.yaml
done
rm -f k8s/*.bak
echo "Done. Check the changes with: git diff k8s"
