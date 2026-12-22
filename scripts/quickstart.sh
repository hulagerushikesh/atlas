#!/usr/bin/env bash
# quickstart.sh — Atlas on your own computer, from a fresh clone to a cited
# answer, in one command. See docs/quickstart.md.
#
#   scripts/quickstart.sh            # asks for your Gemini key the first time
#   GEMINI_API_KEY=... scripts/quickstart.sh
#
# It starts Atlas, a local search database (Qdrant) and a cache (Redis) in
# Docker, downloads the DuckDB 2.0 manual (MIT, ~1.4 MB), indexes it with your
# key, and asks one question to prove the whole path works. Safe to run again:
# a step already done is skipped.
#
# Knobs (all optional):
#   QUICKSTART_QUESTION   the proving question
#   QUICKSTART_MAX_FILES  index only the first N manual pages (CI uses this)
#   API_PORT              where Atlas listens, default 8000
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
START=$(date +%s)
PORT="${API_PORT:-8000}"
API="http://localhost:${PORT}"
NAMESPACE=duckdb
QUESTION="${QUICKSTART_QUESTION:-In DuckDB 2.0, what type is the literal X'CAFE'?}"

step() { printf '\n\033[1m▶ %s\033[0m\n' "$1"; }
fail() { printf '\n\033[31m✗ %s\033[0m\n' "$1" >&2; exit 1; }
elapsed() { echo "$(( $(date +%s) - START ))s"; }

# ── 1. What this needs ────────────────────────────────────────────────────────
step "Checking Docker, Python and curl"
command -v docker >/dev/null || fail "Docker is not installed: https://docs.docker.com/get-docker/"
docker compose version >/dev/null 2>&1 || fail "This needs Docker Compose v2 ('docker compose')."
docker info >/dev/null 2>&1 || fail "Docker is installed but not running. Start Docker Desktop and run this again."
command -v python3 >/dev/null || fail "python3 is needed to download the manual."
command -v curl >/dev/null || fail "curl is needed."

# ── 2. Your settings (written once, never printed) ────────────────────────────
if [[ -f .env ]]; then
  step "Using your existing .env"
else
  step "Writing .env"
  key="${GEMINI_API_KEY:-}"
  if [[ -z "$key" ]]; then
    echo "  Atlas uses your own Gemini key; a free one is at https://aistudio.google.com/apikey"
    read -rsp "  Paste it here (it is not shown): " key
    echo
  fi
  [[ -n "$key" ]] || fail "No key given. Run this again with your Gemini key."
  # Only you can read it. It never leaves this folder except to call Gemini.
  (
    umask 077
    cat > .env <<EOF
# Written by scripts/quickstart.sh. Secret: never commit or share this file.
OPENAI_API_KEY=${key}
OPENAI_BASE_URL=${QUICKSTART_BASE_URL:-https://generativelanguage.googleapis.com/v1beta/openai/}
OPENAI_PRIMARY_MODEL=gemini-3.1-flash-lite
OPENAI_FALLBACK_MODEL=gemini-3.5-flash-lite
OPENAI_EMBEDDING_MODEL=gemini-embedding-001
OPENAI_EMBEDDING_DIMENSIONS=1536
ROUTER_DOMAIN="the DuckDB 2.0 SQL reference and guides: the SQL dialect of the DuckDB database and how to use it from Python and the command line"
ROUTER_DOMAIN_NAMESPACE=${NAMESPACE}
# A safety stop on your own key: questions pause for the day past this many dollars.
BUDGET_DAILY_USD=1
EOF
  )
  unset key
fi

# ── 3. Start the services ─────────────────────────────────────────────────────
step "Starting Atlas, Qdrant and Redis (the first build takes a few minutes)"
# The image copies data/index, which a fresh clone does not have.
mkdir -p data/index
docker compose up -d --build qdrant redis atlas_api
for _ in $(seq 1 90); do
  curl -fsS "${API}/health" >/dev/null 2>&1 && break
  sleep 2
done
curl -fsS "${API}/health" >/dev/null 2>&1 \
  || { docker compose logs --tail 40 atlas_api; fail "Atlas did not start; its last log lines are above."; }
echo "  Atlas is up at ${API} ($(elapsed))"

# ── 4. The sample documents ───────────────────────────────────────────────────
if [[ -f data/corpus/${NAMESPACE}/manifest.json ]]; then
  step "The DuckDB manual is already downloaded"
else
  step "Downloading the DuckDB 2.0 manual"
  python3 scripts/fetch_corpus.py --corpus "${NAMESPACE}" \
    ${QUICKSTART_MAX_FILES:+--max-files "$QUICKSTART_MAX_FILES"}
fi

# ── 5. Index them ─────────────────────────────────────────────────────────────
points=$(curl -fsS "http://localhost:6333/collections/atlas_${NAMESPACE}" 2>/dev/null \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["points_count"] or 0)' 2>/dev/null \
  || echo 0)
if [[ "$points" -gt 0 ]]; then
  step "Already indexed (${points} passages)"
else
  step "Indexing the manual with your key (a minute or two; costs a few rupees at most)"
  # A page or two can time out under a free key's rate limit. A second pass
  # skips every page already indexed and retries only those.
  indexed=no
  for attempt in 1 2 3; do
    if docker compose run --rm --no-deps \
        -v "$PWD/scripts:/app/scripts:ro" \
        -v "$PWD/data/corpus:/app/data/corpus:ro" \
        atlas_api python scripts/ingest.py "data/corpus/${NAMESPACE}" \
          --namespace "${NAMESPACE}" --chunker recursive; then
      indexed=yes; break
    fi
    echo "  Some pages did not index; retrying them (pass ${attempt} of 3)"
    sleep 15
  done
  [[ "$indexed" == yes ]] || fail "Indexing kept failing; check your key's quota, then run this again."
fi

# ── 6. Prove it: one question, one cited answer ───────────────────────────────
step "Asking: ${QUESTION}"
body=$(python3 -c 'import json,sys; print(json.dumps({"query": sys.argv[1], "namespace": sys.argv[2]}))' \
  "$QUESTION" "$NAMESPACE")
reply=""
# The keyword half of search fills from Qdrant within a minute of indexing;
# an answer with no citation yet is retried rather than reported.
for _ in $(seq 1 12); do
  reply=$(curl -fsS -X POST "${API}/query" -H 'Content-Type: application/json' -d "$body") \
    || fail "The question failed. Check your key, then: docker compose logs atlas_api"
  echo "$reply" | python3 -c 'import json,sys; sys.exit(0 if json.load(sys.stdin)["citations"] else 1)' && break
  sleep 10
done
echo "$reply" | python3 -c '
import json, sys
r = json.load(sys.stdin)
print("\n  " + r["answer"].replace("\n", "\n  "))
for c in r["citations"]:
    print("  [%s] %s" % (c["number"], c["source"]))
sys.exit(0 if r["citations"] else 1)
' || fail "Atlas answered without a citation; see docker compose logs atlas_api"

step "Done in $(elapsed). Open ${API}/app to ask your own questions."
echo "  Stop it: docker compose stop    Remove it and its data: docker compose down -v"
