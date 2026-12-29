# TaskFlow on AKS

A small task management REST API running on Azure Kubernetes Service. The app is simple on purpose. The point of the project is everything around it: Terraform, a pipeline without stored passwords, Key Vault, and GitOps.

![Architecture](docs/architecture.png)

## What it uses

| Part | Tool |
|---|---|
| API | Python, FastAPI, Docker |
| Infrastructure | Terraform, state in an Azure Storage Account |
| Hosting | AKS, with Application Gateway for ingress |
| Pipeline | GitHub Actions, signs in to Azure with OIDC |
| Deployment | Argo CD watches the `k8s` folder |
| Secrets | Key Vault, mounted into the pod with the Secrets Store CSI Driver |
| Access | Workload identity, so the app has no storage key |
| Monitoring | Container Insights and an Azure Monitor CPU alert |

## Run it locally

```bash
pip install -r requirements-dev.txt
pytest
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs. Locally, tasks are kept in memory and no API key is needed.

| Method | Path | What it does |
|---|---|---|
| GET | `/healthz` | Health check |
| GET | `/tasks` | List tasks |
| POST | `/tasks` | Create a task |
| GET | `/tasks/{id}` | Get one task |
| PATCH | `/tasks/{id}` | Rename it or mark it done |
| DELETE | `/tasks/{id}` | Delete it |

## Deploy to Azure

You need the Azure CLI, Terraform and kubectl, and the Owner role on the subscription, because Terraform creates role assignments.

**1. Create the infrastructure**

```bash
az login
./scripts/create-state-storage.sh

cd infra
cp backend.hcl.example backend.hcl
cp terraform.tfvars.example terraform.tfvars
terraform init -backend-config=backend.hcl
terraform apply
cd ..
```

`backend.hcl` holds the state storage account name, which the first script prints. `terraform.tfvars` holds the subscription ID and the alert email.

**2. Fill in the Kubernetes files and connect to the cluster**

```bash
./scripts/fill-values.sh
az aks get-credentials -g rg-taskflow -n aks-taskflow
```

**3. Add these variables in GitHub** (Settings > Secrets and variables > Actions > Variables)

| Variable | Terraform output |
|---|---|
| `AZURE_CLIENT_ID` | `github_client_id` |
| `AZURE_TENANT_ID` | `tenant_id` |
| `AZURE_SUBSCRIPTION_ID` | Azure subscription ID |
| `ACR_NAME` | `acr_name` |

Commit the `k8s` changes and push. The pipeline builds the image and updates the tag.

**4. Install Argo CD**

```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl apply -f argocd/application.yaml
```

**5. Try it**

```bash
IP=$(kubectl get ingress taskflow -n taskflow -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
KEY=$(az keyvault secret show --vault-name <key_vault_name> -n taskflow-api-key --query value -o tsv)
curl -H "X-API-Key: $KEY" -H "Content-Type: application/json" -d '{"title":"Write runbook"}' http://$IP/tasks
curl -H "X-API-Key: $KEY" http://$IP/tasks
```

## If something breaks

| Problem | Where to look |
|---|---|
| Pod stuck in `ContainerCreating` | `kubectl describe pod`. Usually the Key Vault mount: check the client ID and the role assignment. |
| `ImagePullBackOff` | The image tag in `k8s/kustomization.yaml`, and the AcrPull role on the cluster. |
| 502 from the gateway | The pods are not ready, or the health probe path is wrong. |
| Pipeline fails at Azure login | The repo or branch does not match the federated credential in `infra/identity.tf`. |

## Clean up

AKS and Application Gateway cost money every hour, so remove everything when you are done:

```bash
cd infra && terraform destroy
```

## What I would add next

- HTTPS with a real domain. It is HTTP only right now, so treat it as a demo.
- Autoscaling for the pods
- Separate dev and prod environments

---
Built with help from AI tools.
