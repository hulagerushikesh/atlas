#!/usr/bin/env bash
# Build and deploy the Atlas API to Cloud Run.
#
# One-time setup (project, APIs, secrets) is in docs/deploy.md. This script is
# the repeatable part: build the image with Cloud Build, push to Artifact
# Registry, roll a new Cloud Run revision. Secrets are referenced by name —
# nothing sensitive passes through this file or the shell history.
#
# The build bakes data/index/ into the image (Dockerfile "COPY data/index/"),
# so this script is the last point at which the sparse half of the corpus can
# still be checked against the dense half in Qdrant. It checks, and refuses.
# See the verify step below for what that is protecting against.
#
# Usage: PROJECT=atlas-rag-rush scripts/deploy_gcp.sh
#        SKIP_BUILD=1 IMAGE_TAG=abc1234 ...   deploy an image already in the registry
#        SKIP_VERIFY=1 ...                    build without checking the index
set -euo pipefail

PROJECT="${PROJECT:-atlas-rag-rush}"
REGION="${REGION:-asia-south1}"
SERVICE="${SERVICE:-atlas-api}"
REPO="${REPO:-atlas}"
IMAGE_TAG="${IMAGE_TAG:-$(git rev-parse --short HEAD)}"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT}/${REPO}/${SERVICE}:${IMAGE_TAG}"

PYTHON="${PYTHON:-.venv/bin/python}"

# Google sign-in's client id is public (every visitor's browser sees it), so it
# is a plain setting, not a secret. The session secret that signs the cookie
# is in Secret Manager as atlas-session-secret.
GOOGLE_CLIENT_ID="${GOOGLE_CLIENT_ID:-797295077194-majuoccs6vt4mbmnrdp3ersf6dd3uiec.apps.googleusercontent.com}"
# Google Drive (E3): its own OAuth client in the atlas-drive-rush project, so
# publishing sign-in never puts the Drive scope up for review. The id is public;
# its secret and the key sealing stored Drive grants are in Secret Manager.
DRIVE_CLIENT_ID="${DRIVE_CLIENT_ID:-448298860606-7jfoqsskgud4h2evcrlpie8djok37idf.apps.googleusercontent.com}"
DRIVE_PUBLIC_URL="${DRIVE_PUBLIC_URL:-https://atlas.hulage.in}"
DRIVE_SCHEDULER_EMAIL="atlas-drive-tick@${PROJECT}.iam.gserviceaccount.com"
# P1 (docs/p1-own-documents.md): strangers try Atlas on their own files.
# On since B5 (2026-12-22). To switch it off at once without a build:
#   gcloud run services update atlas-api --region asia-south1 \
#     --update-env-vars SELF_SERVE_ENABLED=false
# 20 sheets, not the design's 50, until the free search database's memory is
# seen under real use. The owner org sees the strangers' numbers on its overview.
SELF_SERVE_ENABLED="${SELF_SERVE_ENABLED:-true}"
SELF_SERVE_MAX_SHEETS="${SELF_SERVE_MAX_SHEETS:-20}"
SELF_SERVE_OWNER_ORG="${SELF_SERVE_OWNER_ORG:-org_2909e89e71b0b3fd}"

# ── Index gate ────────────────────────────────────────────────────────────────
#
# The BM25 file travels inside the image; the dense vectors do not, they are
# already live in Qdrant the moment an ingest finishes. So the two halves of
# the corpus are deployed by different mechanisms at different times, and
# between them production runs a hybrid whose halves disagree — it answers
# every query and scores badly rather than failing, which is why it went
# unnoticed for a week.
#
# Two real incidents this gate would have caught:
#   2026-09-27  an ingest went to the wrong namespace, changed nothing, and
#               the deploy that followed re-baked the pre-header index.
#   2026-09-28  an ingest lost 37 of 155 files to Qdrant timeouts, leaving
#               dense at 2090/4020 headers against sparse at 3950/4020.
# Both runs looked like successes. Point counts, file sizes and mtimes all
# agreed; only the per-chunk content hashes did not.
#
# Free to run — Qdrant scrolls and a local file read, no embeddings, no LLM —
# so there is no argument for skipping it that is worth the failure mode.
verify_index() {
  if [[ -n "${SKIP_VERIFY:-}" ]]; then
    echo "!  SKIP_VERIFY set — building an index nobody checked." >&2
    return 0
  fi

  if [[ ! -x "${PYTHON}" ]]; then
    echo "!  ${PYTHON} not found; skipping the index check." >&2
    echo "   Set PYTHON=... or SKIP_VERIFY=1 to say that was deliberate." >&2
    return 0
  fi

  # Exactly the namespaces the image will carry: every directory under
  # data/index/ with a BM25 file in it, since that is what COPY takes.
  local args=() ns
  for dir in data/index/*/; do
    [[ -f "${dir}bm25_index.json" ]] || continue
    ns="$(basename "${dir}")"
    args+=(--namespace "${ns}")
  done

  if [[ ${#args[@]} -eq 0 ]]; then
    echo "!  no BM25 index under data/index/ — the image will ship without one." >&2
    return 0
  fi

  echo "→ verifying the index this build will bake in"
  if ! "${PYTHON}" scripts/verify_index.py "${args[@]}"; then
    cat >&2 <<'EOF'

Refusing to build: the index does not agree with Qdrant.

Baking it now ships a hybrid whose halves disagree, which answers queries
and scores badly instead of failing. Re-run the ingest for the namespace
named above, verify, then deploy:

  .venv/bin/python scripts/ingest.py data/corpus/fastapi --namespace default
  .venv/bin/python scripts/verify_index.py --namespace default

SKIP_VERIFY=1 overrides this if you know why the two differ.
EOF
    return 1
  fi
}

# ── Access-list gate (E2) ─────────────────────────────────────────────────────
#
# From E2.1 both searches read only passages that carry an access list, and a
# passage without one is readable by nobody. Deploying that code before
# scripts/migrate_acl.py --apply has run answers every question "not covered"
# — a failure that looks like a quiet day. Free: two Qdrant counts per sheet.
verify_acl() {
  if [[ -n "${SKIP_VERIFY:-}" || ! -x "${PYTHON}" ]]; then
    return 0
  fi
  echo "→ checking every passage has an access list"
  if ! "${PYTHON}" scripts/migrate_acl.py --check; then
    echo "Refusing to deploy: run scripts/migrate_acl.py --apply first." >&2
    return 1
  fi
}

verify_acl

# ── Release gate (E6.3) ───────────────────────────────────────────────────────
#
# Free: reads eval_data/release_gate.json. Refuses when the last 40-question
# run failed, or when answer code or the model settings above changed since
# the commit it measured. Run `python scripts/release_gate.py` (≈₹15) then.
if [[ -z "${SKIP_GATE:-}" && -x "${PYTHON}" ]]; then
  if ! "${PYTHON}" scripts/release_gate.py --check; then
    echo "Refusing to deploy: run python scripts/release_gate.py (≈₹15), or SKIP_GATE=1." >&2
    exit 1
  fi
elif [[ -n "${SKIP_GATE:-}" ]]; then
  echo "→ SKIP_GATE set; answers not checked against the release gate"
fi

if [[ -z "${SKIP_BUILD:-}" ]]; then
  verify_index
  echo "→ building ${IMAGE}"
  gcloud builds submit --project "${PROJECT}" --tag "${IMAGE}" --quiet .
else
  # Nothing here can see inside an image built earlier, so there is nothing
  # honest to check. Say so rather than printing a check that did not happen.
  echo "→ SKIP_BUILD set; deploying existing ${IMAGE}"
  echo "   index not checked — it is whatever was baked when that tag was built"
fi

# E5.1: keyword search runs in Qdrant. Fill each sheet's keyword collection
# from its passages before the new revision searches it (free, about a minute;
# again after the deploy, for anything indexed meanwhile).
fill_keyword_index() {
  echo "→ filling keyword collections ($1)"
  "${PYTHON}" scripts/build_keyword_index.py
}
fill_keyword_index "before"

echo "→ deploying ${SERVICE} to ${REGION}"
gcloud run deploy "${SERVICE}" \
  --project "${PROJECT}" --region "${REGION}" \
  --image "${IMAGE}" \
  --platform managed --allow-unauthenticated \
  --cpu 1 --memory 2Gi --concurrency 8 \
  --min-instances 0 --max-instances 2 \
  --timeout 120 \
  --startup-probe "httpGet.path=/warm,httpGet.port=8080,periodSeconds=10,\
timeoutSeconds=10,failureThreshold=20,initialDelaySeconds=0" \
  --set-env-vars "AUTH_ENABLED=true,AUTH_STORE=firestore,RERANKER_ENABLED=true,\
BUDGET_DAILY_USD=${BUDGET_DAILY_USD:-0.60},BUDGET_STORE=firestore,\
BUDGET_DEMO_NAMESPACE=duckdb,BUDGET_DEMO_USD=${BUDGET_DEMO_USD:-0.11},BUDGET_DEMO_RPM=3,\
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/,\
OPENAI_PRIMARY_MODEL=gemini-3.1-flash-lite,OPENAI_FALLBACK_MODEL=gemini-3.5-flash-lite,\
OPENAI_EMBEDDING_MODEL=gemini-embedding-001,OPENAI_EMBEDDING_DIMENSIONS=1536,\
ROUTER_DOMAIN=the DuckDB 2.0 SQL reference and guides: the SQL dialect of the DuckDB database and how to use it from Python and the command line,\
ROUTER_DOMAIN_NAMESPACE=duckdb,\
ATLAS_INDEX_DIR=/app/data/index,GOOGLE_CLOUD_PROJECT=${PROJECT},\
RETRIEVAL_KEYWORD_STORE=qdrant,ANSWER_CACHE_STORE=firestore,\
GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID},\
DRIVE_CLIENT_ID=${DRIVE_CLIENT_ID},DRIVE_PUBLIC_URL=${DRIVE_PUBLIC_URL},\
DRIVE_SCHEDULER_EMAIL=${DRIVE_SCHEDULER_EMAIL},\
SELF_SERVE_ENABLED=${SELF_SERVE_ENABLED},SELF_SERVE_MAX_SHEETS=${SELF_SERVE_MAX_SHEETS},\
SELF_SERVE_OWNER_ORG=${SELF_SERVE_OWNER_ORG},\
REDIS_URL=" \
  --set-secrets "OPENAI_API_KEY=atlas-openai-api-key:latest,\
QDRANT_URL=atlas-qdrant-url:latest,\
QDRANT_API_KEY=atlas-qdrant-api-key:latest,\
ADMIN_SECRET=atlas-admin-secret:latest,\
SESSION_SECRET=atlas-session-secret:latest,\
DRIVE_CLIENT_SECRET=atlas-drive-client-secret:latest,\
DRIVE_TOKEN_KEY=atlas-drive-token-key:latest" \
  --quiet

# The daily backup job (scripts/setup_backup_gcp.sh) runs the same image, so
# it moves with every deploy instead of staying on the one it was made with.
if gcloud run jobs describe atlas-backup --project "${PROJECT}" --region "${REGION}" \
     >/dev/null 2>&1; then
  echo "→ moving the atlas-backup job to ${IMAGE}"
  gcloud run jobs update atlas-backup --project "${PROJECT}" --region "${REGION}" \
    --image "${IMAGE}" --quiet >/dev/null
fi

fill_keyword_index "after"

gcloud run services describe "${SERVICE}" --project "${PROJECT}" --region "${REGION}" \
  --format 'value(status.url)'
