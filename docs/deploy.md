# Atlas — Deployment Guide

## Local full stack (dev)

```bash
make docker-up        # Qdrant + Redis
make serve            # API at http://localhost:8010
```

## Local full stack with monitoring

```bash
make docker-up        # Qdrant + Redis + Atlas API
make monitor-up       # Prometheus (9090) + Grafana (3000)
```

Open Grafana at <http://localhost:3000> — username `admin`, password `admin`.
The **Atlas Overview** dashboard is pre-loaded.

---

## Google Cloud Run (production)

Topology, chosen for a portfolio service that must cost ≈₹0 while idle:

| Piece | Choice | Why |
|---|---|---|
| API | Cloud Run, `asia-south1`, 1 vCPU / 2 GiB, min 0 max 2 | Scales to zero; the torch image cold-starts in ~15 s, acceptable for a demo |
| Vectors | Qdrant Cloud free cluster (1 GiB RAM, 4 GiB disk) | 4,020 chunks × 1536 d ≈ 25 MB; ₹0 |
| BM25 | `data/index/<ns>/bm25_index.json` baked into the image | 3.5 MB; one artifact, no bucket to mount; corpus is static for the demo |
| API keys | Firestore (`AUTH_STORE=firestore`) | Disk is ephemeral; SQLite would reset every deploy |
| Cache / rate limit / spend cap | In-process fallbacks (no Redis) | One instance most of the time; Memorystore is ₹2,500/mo minimum |
| Secrets | Secret Manager, referenced by name in the deploy | Never in env files, images or shell history |

### One-time setup

```bash
PROJECT=atlas-rag-rush       # any globally unique id; `atlas-rag` is taken
REGION=asia-south1
gcloud projects create $PROJECT
gcloud billing projects link $PROJECT --billing-account <ACCOUNT_ID>
gcloud config set project $PROJECT
gcloud services enable run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com secretmanager.googleapis.com \
  firestore.googleapis.com
gcloud artifacts repositories create atlas --repository-format docker --location $REGION
gcloud firestore databases create --location $REGION --type firestore-native
```

Billing must be linked before the API enables: `gcloud services enable` fails
on a project without it.

Secrets — each value is read from a local file or generated, never typed
into a terminal that keeps history:

```bash
grep '^OPENAI_API_KEY=' .env | cut -d= -f2- | tr -d '\n' \
  | gcloud secrets create atlas-openai-api-key --data-file=-
printf '%s' 'https://<cluster>.cloud.qdrant.io:6333' \
  | gcloud secrets create atlas-qdrant-url --data-file=-
grep '^QDRANT_API_KEY=' .env | cut -d= -f2- | tr -d '\n' \
  | gcloud secrets create atlas-qdrant-api-key --data-file=-
openssl rand -hex 24 | tr -d '\n' | gcloud secrets create atlas-admin-secret --data-file=-
openssl rand -base64 48 | tr -d '\n' | gcloud secrets create atlas-session-secret --data-file=-
```

`atlas-session-secret` signs the sign-in cookie (added at T21). Replacing it
signs everyone out, nothing else. Google sign-in's client id is public and is
a plain setting in `scripts/deploy_gcp.sh`.

Grant the Cloud Run service account access to them and to Firestore:

```bash
SA=$(gcloud projects describe $PROJECT --format 'value(projectNumber)')-compute@developer.gserviceaccount.com
for s in atlas-openai-api-key atlas-qdrant-url atlas-qdrant-api-key atlas-admin-secret atlas-session-secret; do
  gcloud secrets add-iam-policy-binding $s --member serviceAccount:$SA --role roles/secretmanager.secretAccessor
done
gcloud projects add-iam-policy-binding $PROJECT --member serviceAccount:$SA --role roles/datastore.user
```

### Deploy

```bash
make deploy-gcp                          # PROJECT defaults to atlas-rag-rush
SKIP_BUILD=1 IMAGE_TAG=0fdd0b2 scripts/deploy_gcp.sh   # roll an image already built
SKIP_VERIFY=1 scripts/deploy_gcp.sh      # build without checking the index
```

Builds with Cloud Build (free tier: 120 min/day, ~3 min per build), pushes to
Artifact Registry, rolls a revision. The script pins model, provider and budget
env vars; change them there, not in the console, so the deploy stays
reproducible.

Before it builds, the script runs `scripts/verify_index.py` over every
namespace under `data/index/` — the ones `COPY data/index/` is about to bake —
and refuses if the BM25 file disagrees with the Qdrant collection it is
supposed to be half of. That state is not a build failure, it is worse: the
image serves every query and scores badly. It has happened twice, once from an
ingest that went to the wrong namespace and once from an ingest that lost 37
files to Qdrant timeouts, and both runs looked like successes. The check is
read-only and free. `SKIP_VERIFY=1` bypasses it; `SKIP_BUILD=1` skips it
because nothing here can see inside an image built earlier.

`.gcloudignore` is required, not optional: without it `gcloud builds submit`
falls back to `.gitignore`, which excludes `data/`, and the build fails at
`COPY data/index/`. The file simply includes `.dockerignore`.

### Load the corpus

Ingest runs from your machine against the cloud Qdrant — the API's ingest
endpoint would time out on 155 files — and writes the BM25 file that the next
image build bakes in:

Point `QDRANT_URL` / `QDRANT_API_KEY` in `.env` at the cloud cluster, then:

```bash
.venv/bin/python scripts/ingest.py --namespace duckdb --glob '**/*.md' data/corpus/duckdb
make deploy-gcp                       # picks up data/index/default/bm25_index.json
```

Chunk ids are deterministic (uuid5), so the local BM25 file and the cloud
Qdrant collection agree even though they were written by separate runs. Build
the image *after* the ingest — the BM25 file is baked in, so an image built
first ships a stale index.

The LLM env vars keep the `OPENAI_` prefix even on Gemini: the prefix names the
wire protocol, and `OPENAI_BASE_URL` points at Gemini's OpenAI-compatible
endpoint. Renaming them to `GEMINI_*` makes `OpenAIConfig` fail with
`api_key Field required`.

### Custom domain

Cloud Run refuses domain mappings in `asia-south1` (501, "Creating domain
mappings is not allowed in asia-south1"), so `atlas.hulage.in` is fronted by a
Vercel project that rewrites every path to the service URL — the same shape as
Finertia, and cheaper than the ₹1,500/mo a global load balancer would cost for
one small service. See `proxy/README.md`.

DNS lives on Cloudflare: a **CNAME** for `atlas` pointing at the target Vercel
prints (`<hash>.vercel-dns-017.com`), with the orange cloud **off** — proxying
it through Cloudflare would break Vercel's own certificate issuance. Vercel
issues a Let's Encrypt certificate within a minute of the record resolving.

```bash
vercel project add atlas            # non-interactive; `vercel link` prompts
vercel link --yes --project atlas
vercel --prod --yes
vercel domains add atlas.hulage.in atlas
```

A freshly added record can be missing locally long after it resolves publicly,
because the resolver caches the NXDOMAIN. Verify against the edge instead of
waiting:

```bash
IP=$(dig +short @1.1.1.1 <hash>.vercel-dns-017.com A | head -1)
curl -s --resolve atlas.hulage.in:443:$IP -o /dev/null \
  -w '%{http_code}\n' https://atlas.hulage.in/health
```

### First API key

```bash
ADMIN=$(gcloud secrets versions access latest --secret atlas-admin-secret)
curl -s -X POST https://<service-url>/keys -H "X-Admin-Secret: $ADMIN" \
  -H 'Content-Type: application/json' -d '{"name":"demo","rate_limit_rpm":10}'
```

The key is returned once. Paste it into the console's Settings dialog.

### Cost

Idle: ₹0 (Cloud Run min-instances 0, Qdrant free tier, Firestore free tier).
Artifact Registry is the one cost that grows on its own: every deploy pushes a
new ~540 MB image and almost nothing dedupes, because the `uv pip install`
layer gets a fresh digest each build (no `--cache-from`). Seven tags reached
3.8 GB, ≈₹30/mo. Prune to the serving image plus one rollback:

```bash
gcloud artifacts docker images list <repo>/atlas-api --include-tags \
  --format='table(TAGS,CREATE_TIME,DIGEST)' --project atlas-rag-rush
gcloud run revisions list --service atlas-api --region asia-south1 \
  --format='table(METADATA.NAME,SPEC.containers[0].image)'   # what is referenced
gcloud artifacts docker images delete <repo>/atlas-api@<digest> --delete-tags --quiet
```

Deleting an image a revision references makes that revision permanently
un-startable, so check the second listing before the third command. The
repository's reported size lags deletions by hours — trust the tag listing,
not `Repository Size`.

A cleanup policy now does this automatically
(`infra/artifact-registry-cleanup.json`, applied with
`gcloud artifacts repositories set-cleanup-policies`): keep the three most
recent versions, delete anything else past seven days. Keep rules win over
delete rules, so the three newest are safe at any age.

The failure mode it introduces: after three more deploys, an image older than
a week is gone, and a Cloud Run revision pointing at it can no longer start.
Three is two rollback targets deep, which is more than has ever been needed
here — but before a risky deploy, either note the digest of the image worth
returning to or raise `keepCount` for the day. Set `--dry-run` on the
repository first if the policy is ever changed; it logs what would be deleted
and removes nothing. Per query ≈₹0.02 in Gemini tokens,
capped by `BUDGET_DAILY_USD` (429 past it). One full corpus ingest ≈₹1 in
embeddings; re-runs skip unchanged documents and cost ₹0. Set a billing budget
alert at ₹200/mo in the console as a backstop.

---

## Environment variables (production)

| Variable | Required | Notes |
|----------|----------|-------|
| `OPENAI_API_KEY` | Yes | |
| `QDRANT_URL` | Yes | Qdrant Cloud URL |
| `QDRANT_API_KEY` | Yes (cloud) | Leave blank for local |
| `REDIS_URL` | No | Set to `""` on Cloud Run: empty means deliberately absent, so `/health` reports `ok (disabled)` instead of `degraded`. In-process cache, rate limiter and spend counter take over |
| `AUTH_ENABLED` | Recommended | `true` in production |
| `ADMIN_SECRET` | When auth on | Random secret for the key-lifecycle routes (`POST`/`GET /keys`, `PATCH /keys/{id}`) |
| `AUTH_STORE` | No | `sqlite` (default) or `firestore` (Cloud Run) |
| `BUDGET_STORE` | No | `auto` (Redis if present, else in-process) or `firestore`. Cloud Run needs `firestore`: an in-process counter dies with the instance, so scale-to-zero would reset the daily cap on every cold start |
| `BUDGET_DAILY_USD` | Recommended | Daily spend cap; `0` disables |
| `SENTRY_DSN` | No | From sentry.io project settings |
| `LOG_LEVEL` | No | Default `INFO` |

---

## Health check

```
GET /health
```

Returns `200 ok` when Qdrant and Redis are reachable; `503` when Qdrant is down.
Cloud Run uses it as the startup probe.

## Prometheus metrics

```
GET /metrics
```

Standard Prometheus text exposition. Scrape from your Prometheus instance or
use the bundled `monitoring/prometheus.yml` with `make monitor-up`.

## Google Drive (E3)

Drive's OAuth client lives in its own project, `atlas-drive-rush` (Drive API
on, consent screen in Testing, scope `drive.readonly`, redirect URI
`https://atlas.hulage.in/connectors/drive/callback`), so publishing sign-in
never puts the Drive scope up for Google's review. Its client id is a plain
setting in `scripts/deploy_gcp.sh`. Two secrets, created without being shown:

```bash
python3 -c "import json,glob;print(json.load(open(glob.glob('$HOME/Downloads/client_secret_*.json')[0]))['web']['client_secret'],end='')" \
  | gcloud secrets create atlas-drive-client-secret --data-file=- --project=atlas-rag-rush
python3 -c "import base64,os;print(base64.urlsafe_b64encode(os.urandom(32)).decode(),end='')" \
  | gcloud secrets create atlas-drive-token-key --data-file=- --project=atlas-rag-rush
```

Replacing `atlas-drive-token-key` makes every stored Drive grant unreadable:
each sheet then asks its editor to reconnect. `scripts/setup_drive_gcp.sh`
(re-runnable) lets the service read both, creates the `atlas-drive-tick`
service account, and creates the 5-minute `atlas-drive-tick` Scheduler job,
whose OIDC audience must equal `DRIVE_PUBLIC_URL`. While the consent screen
is in Testing, a Drive grant lapses after 7 days; the panel then says
"Reconnect Drive".

## The audit record (E4.1)

Entries live in Firestore under `atlas_audit/{org}/audit_entries`, each with
an `expires_at` timestamp set from the organisation's retention setting
(default 90 days; admins change it in Admin → Questions → Activity). One TTL policy,
once, makes Firestore delete expired entries (free; deletion happens within
about a day of expiry):

```bash
gcloud firestore fields ttls update expires_at --collection-group=audit_entries \
  --enable-ttl --project=atlas-rag-rush
```

Question text is withheld from the general logs (E4.2); set
`LOG_QUESTIONS=true` only on a laptop.

## Backups and the restore drill (E5.4)

`scripts/setup_backup_gcp.sh` (once, after a deploy) turns on Firestore's
daily backup (kept 7 days) and a daily 03:00 IST Cloud Run job, `atlas-backup`,
that dumps every Qdrant collection to `gs://atlas-rag-rush-backups` (kept 14
days). Passages are the copy that matters: Atlas keeps no original files, so
without the dump a lost collection means re-uploading and re-embedding.
About ₹2 a month.

The drill restores the newest dump of each collection under a `drill__`
name (never shown as a sheet), checks counts, text, access lists, embeddings
and search, and restores the newest Firestore backup into a scratch
database, counts every collection against the live one, then deletes both:

```bash
QDRANT_URL="$(gcloud secrets versions access latest --secret=atlas-qdrant-url)" \
QDRANT_API_KEY="$(gcloud secrets versions access latest --secret=atlas-qdrant-api-key)" \
  .venv/bin/python -m atlas.backup drill --bucket atlas-rag-rush-backups
```

It exits non-zero on any problem. Real recovery is the same restore without
the prefix: `restore_collection(client, meta, blob, "atlas_<sheet>")` after
deleting the damaged collection, and `gcloud firestore databases restore`.
Measured 2026-11-28: 8,023 passages restored and checked in 96 s.

The keyword collections (`atlas_*__kw`, E5.1) are not dumped: they are
rebuilt from the passages by `scripts/build_keyword_index.py`, which the deploy
runs. Cached answers (`atlas_answer_cache`, E5.2) are not counted by the drill.

## Shared answer cache (E5.2)

`ANSWER_CACHE_STORE=firestore` (set by the deploy) keeps answers in
`atlas_answer_cache`, one document each, so every server reuses them. A
Firestore TTL policy on `expires_at` removes them after the cache TTL (1 h);
it was turned on with:

```bash
gcloud firestore fields ttls update expires_at \
  --collection-group=atlas_answer_cache --enable-ttl --project atlas-rag-rush
```

## Finding one request (E5.4)

Every request gets an id: it is in the `X-Request-ID` header, in any error
message, and (first 8 characters, "ref") on each Admin → Questions → Activity entry.
Every log line of that request carries it, and, with `GOOGLE_CLOUD_PROJECT`
set by the deploy, Cloud Run's trace too, so Logs Explorer shows our lines
under the platform's request entry. Lines carry `severity`, so filtering on
errors works. Each `query_complete` line names its steps' times (`stage_ms`)
and whether the answer was a refusal. Free:

```bash
.venv/bin/python scripts/trace_request.py 1a2b3c4d     # one request, step by step
.venv/bin/python scripts/trace_request.py --recent 20  # last questions, slowest step
```

Question text is never in the logs (E4.2); the Activity entry holds it.

## Speed targets and the load test (E5.3)

Measured on the live site 2026-11-30 (2 servers at most, 1 CPU each, 8
requests at a time each), with a key made for the test and revoked after.
Cost ≈₹20 (90 new answers, ₹18 of model calls).

| Kind of question | Rate sent | Result |
|---|---|---|
| Asked before (cache) | 50 a second for 60 s | **3,000 of 3,000 answered**, p50 133 ms, p95 227 ms, p99 335 ms |
| New, 1 every 4 s | 0.25 a second | all answered, p50 9.4 s, p95 31 s |
| New, 1 every 2 s | 0.5 a second | all answered, p50 13 s, p95 30 s; served 0.27 a second |
| New, 1 a second | 1 a second | all answered, p50 35 s, p95 90 s; served 0.31 a second |

Targets: a repeated question under 1 s (p95) at 50 a second; a new question
under 15 s (p50) up to one every 4 s. New answers top out near **0.3 a
second**: both servers' CPUs reach ~0.9 and the search step (passage
re-ranking on the CPU) grows from 1 s to 9–43 s; generation stays near 1 s.
More servers or a lighter re-ranker would raise it; not needed at today's use.
Uptime is not yet measured continuously (only the weekly check).

```bash
ATLAS_LOAD_KEY=... .venv/bin/python scripts/load_test.py --rate 50 --seconds 60 \
  --fresh-rates 0.25,0.5,1 --fresh-seconds 40     # warm set ≈₹4, fresh ≈₹15
```

## The keep-warm job

`atlas-keepwarm` is a Cloud Scheduler job, created by hand rather than by
`scripts/deploy_gcp.sh`, so it survives deploys and is not reproduced by
them. If it is ever deleted, recreate it with every flag below — two of
them are load-bearing and neither is a gcloud default:

```bash
gcloud scheduler jobs create http atlas-keepwarm \
  --location=asia-south1 \
  --project=atlas-rag-rush \
  --schedule="*/10 * * * *" \
  --uri="https://atlas-api-cde2q3b7lq-el.a.run.app/warm" \
  --http-method=GET \
  --attempt-deadline=120s
```

`--uri` must be `/warm`, not `/health`. The ping exists to put the
cross-encoder into a cold instance, and `/health` does not load it — it
answers in about a second and leaves the instance exactly as cold as it
found it. Cloud Run allocates CPU per request on this service, so the
lifespan's background warm cannot finish on its own; a request is the only
time there is CPU to finish it in.

`--attempt-deadline=120s` matters for the same reason. The gcloud default
is **60 s**, which was ample against `/health` and is not against `/warm`:
the load measured **37.0 s in-handler and 54.1 s wall** on
`atlas-api-00020-pcg`, and a cold instance pays container start on top. A
60 s deadline would therefore fail first on precisely the cold instance the
job exists for, then retry against a load already in flight. 120 s matches
the service's own `timeoutSeconds`, so the scheduler gives up no earlier
than Cloud Run does.

Note the hostname. The job must call the Cloud Run URL directly, not
`atlas.hulage.in` — the custom domain goes through a Vercel rewrite, and a
keep-warm that depends on the proxy stops testing the thing it is keeping
warm.

Check it with:

```bash
gcloud scheduler jobs describe atlas-keepwarm --location=asia-south1 --project=atlas-rag-rush --format="value(state, attemptDeadline, httpTarget.uri)"
```

Expected: `ENABLED  120s  https://atlas-api-cde2q3b7lq-el.a.run.app/warm`.

## The startup probe

`scripts/deploy_gcp.sh` sets a Cloud Run startup probe on `/warm`:

```
--startup-probe "httpGet.path=/warm,httpGet.port=8080,periodSeconds=10,
                 timeoutSeconds=10,failureThreshold=20,initialDelaySeconds=0"
```

An instance is not routed traffic until that probe succeeds, which means
it is not routed traffic until the cross-encoder is loaded. Cloud Run's
default is a TCP check on the port, so before this an instance was ready
the moment uvicorn bound — about 11 s — with 43 s of model still to come,
charged to whichever request arrived first. Measured on
`atlas-api-00024-5ht`: the first `/query` against a freshly deployed
revision went from **48.82 s to 12.21 s**, and the startup log shows
`reranker_loaded_lazily 38.08` happening inside startup rather than inside
a request.

The shape of the settings follows from `timeoutSeconds <= periodSeconds`.
A probe that waits long enough for a 43 s load in one attempt would also
have to wait that long before its *first* attempt, so instead this polls
every 10 s and lets attempts fail: the early ones get connection-refused
while uvicorn binds, the next ones call `/warm` and time out while the
load runs behind them, and the first one that lands after the model is in
returns immediately and the instance goes ready. `failureThreshold=20`
gives a 200 s budget against the ~53 s actually needed.

**`/warm` must keep answering 200 when the model fails to load.** It
reports the failure in the body (`{"reranker": "failed"}`) and not in the
status, deliberately. An error status here does not degrade the service —
the instance never becomes ready, and with `--max-instances 2` that is the
whole service. `tests/unit/api/test_warm_endpoint.py` pins this in
`TestTheStartupProbeCannotBrickAnInstance`; before the probe existed
nothing did, and a change to 503-on-failure would have shipped green.

### What it costs

Revision readiness went from roughly 15-20 s to **73 s**. That is paid on
every deploy, and on every scale-up: a second instance now takes ~73 s to
start carrying load instead of ~15 s.

The case to watch is **scale to zero**. With the probe, a visitor arriving
at a service with no running instance waits for the model before seeing
the landing page — about 73 s, against the 11 s the lazy loading bought.
`atlas-keepwarm` every ten minutes is what keeps that from happening, so
the probe makes that job load-bearing for a second reason. If the job is
ever disabled, disable the probe with it.
