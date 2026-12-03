#!/usr/bin/env bash
# Configure the free Google Drive reader for this repo; does not change billing.
set -eu
P=${1:-}
if [[ ! "$P" =~ ^[a-z][a-z0-9-]{4,28}[a-z0-9]$ ]]; then
  echo "Usage: bash square-drive-setup.sh PROJECT_ID" >&2
  exit 2
fi
POOL=square-actions
PROVIDER=github-main
SA="square-drive-reader@$P.iam.gserviceaccount.com"
RULE="assertion.repository_owner_id == '195806977' && assertion.repository_id == '1270921268' && assertion.ref == 'refs/heads/main' && assertion.workflow_ref == 'Pozitivehero1/binance-square-bot-/.github/workflows/run.yml@refs/heads/main'"

N=$(gcloud projects describe "$P" --format='value(projectNumber)')
test -n "$N"
gcloud services enable drive.googleapis.com iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com cloudresourcemanager.googleapis.com --project="$P"

gcloud iam service-accounts describe "$SA" --project="$P" >/dev/null 2>&1 ||
  gcloud iam service-accounts create square-drive-reader --display-name="Square Drive reader" --project="$P"

gcloud iam workload-identity-pools describe "$POOL" --location=global --project="$P" >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools create "$POOL" --location=global --display-name="Binance Square GitHub" --project="$P"

if gcloud iam workload-identity-pools providers describe "$PROVIDER" --workload-identity-pool="$POOL" --location=global --project="$P" >/dev/null 2>&1; then
  EXISTING=$(gcloud iam workload-identity-pools providers describe "$PROVIDER" --workload-identity-pool="$POOL" --location=global --project="$P" --format='value(attributeCondition)')
  if [ "$EXISTING" != "$RULE" ]; then
    echo "Existing GitHub provider has a different restriction; stop." >&2
    exit 1
  fi
else
  gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" --workload-identity-pool="$POOL" --location=global --project="$P" --display-name="Square GitHub main" --issuer-uri="https://token.actions.githubusercontent.com" --attribute-mapping="google.subject=assertion.sub,attribute.repository_id=assertion.repository_id" --attribute-condition="$RULE"
fi

RESOURCE="projects/$N/locations/global/workloadIdentityPools/$POOL"
gcloud iam service-accounts add-iam-policy-binding "$SA" --project="$P" --role=roles/iam.workloadIdentityUser --member="principalSet://iam.googleapis.com/$RESOURCE/attribute.repository_id/1270921268"

printf 'SERVICE_ACCOUNT=%s\nWIF_PROVIDER=%s/providers/%s\n' "$SA" "$RESOURCE" "$PROVIDER"
