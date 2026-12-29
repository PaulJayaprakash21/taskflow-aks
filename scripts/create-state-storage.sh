#!/usr/bin/env bash
# Creates the storage account for the Terraform state. Run once.
set -euo pipefail

RG=rg-tfstate
LOCATION=canadacentral
ACCOUNT="sttfstate$RANDOM$RANDOM"

az group create -n "$RG" -l "$LOCATION" -o none
az storage account create -n "$ACCOUNT" -g "$RG" -l "$LOCATION" \
  --sku Standard_LRS --min-tls-version TLS1_2 --allow-blob-public-access false -o none
az storage container create -n tfstate --account-name "$ACCOUNT" --auth-mode key -o none

echo "Put this name in infra/backend.hcl: $ACCOUNT"
