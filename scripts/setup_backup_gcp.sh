#!/usr/bin/env bash
# One-time Google Cloud setup for backups (E5.4, T45). Safe to re-run.
#
#   1. a private bucket that deletes dumps older than 14 days
#   2. Firestore's own daily backup, kept 7 days
#   3. the atlas-backup Cloud Run job (same image as the service) that dumps
#      every Qdrant collection into the bucket
#   4. a Cloud Scheduler job that runs it daily at 03:00 India time
#   5. one run now, so a backup exists before the drill
#
# Run after scripts/deploy_gcp.sh: the job uses the image the service runs,
# and that image must contain atlas.backup. Restore drill: docs/deploy.md.
# Cost: about ₹2 a month (≈50 MB a day kept 14 days; the job fits the free tier).
# Usage: scripts/setup_backup_gcp.sh
set -euo pipefail

PROJECT="${PROJECT:-atlas-rag-rush}"
REGION="${REGION:-asia-south1}"
SERVICE="${SERVICE:-atlas-api}"
BUCKET="${BACKUP_BUCKET:-${PROJECT}-backups}"
JOB="atlas-backup"
TRIGGER_SA="atlas-backup-trigger@${PROJECT}.iam.gserviceaccount.com"
RUN_SA="$(gcloud projects describe "${PROJECT}" --format 'value(projectNumber)')-compute@developer.gserviceaccount.com"

if ! gcloud storage buckets describe "gs://${BUCKET}" --project "${PROJECT}" >/dev/null 2>&1; then
  echo "→ creating gs://${BUCKET}"
  gcloud storage buckets create "gs://${BUCKET}" --project "${PROJECT}" --location "${REGION}" \
    --uniform-bucket-level-access --public-access-prevention --quiet
fi
LIFECYCLE="$(mktemp)"
trap 'rm -f "${LIFECYCLE}"' EXIT
echo '{"rule":[{"action":{"type":"Delete"},"condition":{"age":14}}]}' > "${LIFECYCLE}"
gcloud storage buckets update "gs://${BUCKET}" --lifecycle-file "${LIFECYCLE}" --quiet >/dev/null
gcloud storage buckets add-iam-policy-binding "gs://${BUCKET}" \
  --member "serviceAccount:${RUN_SA}" --role roles/storage.objectCreator --quiet >/dev/null
echo "→ gs://${BUCKET}: private, 14-day expiry, writable by the job"

if [[ -z "$(gcloud firestore backups schedules list --project "${PROJECT}" \
            --database '(default)' --format 'value(name)')" ]]; then
  echo "→ turning on Firestore's daily backup (kept 7 days)"
  gcloud firestore backups schedules create --project "${PROJECT}" --database '(default)' \
    --recurrence daily --retention 7d --quiet >/dev/null
fi

IMAGE="$(gcloud run services describe "${SERVICE}" --project "${PROJECT}" --region "${REGION}" \
  --format 'value(spec.template.spec.containers[0].image)')"
JOB_FLAGS=(--project "${PROJECT}" --region "${REGION}" --image "${IMAGE}"
           --command python
           # "=" form: a value starting with "-" is otherwise read as a flag.
           "--args=-m,atlas.backup,dump,--bucket,${BUCKET}"
           --set-secrets "QDRANT_URL=atlas-qdrant-url:latest,QDRANT_API_KEY=atlas-qdrant-api-key:latest"
           --service-account "${RUN_SA}" --cpu 1 --memory 1Gi
           --task-timeout 15m --max-retries 1 --quiet)
if gcloud run jobs describe "${JOB}" --project "${PROJECT}" --region "${REGION}" >/dev/null 2>&1; then
  echo "→ updating the ${JOB} job"
  gcloud run jobs update "${JOB}" "${JOB_FLAGS[@]}" >/dev/null
else
  echo "→ creating the ${JOB} job"
  gcloud run jobs create "${JOB}" "${JOB_FLAGS[@]}" >/dev/null
fi

if ! gcloud iam service-accounts describe "${TRIGGER_SA}" --project "${PROJECT}" >/dev/null 2>&1; then
  echo "→ creating ${TRIGGER_SA}"
  gcloud iam service-accounts create atlas-backup-trigger --project "${PROJECT}" \
    --display-name "Atlas daily backup (Cloud Scheduler)"
fi
gcloud run jobs add-iam-policy-binding "${JOB}" --project "${PROJECT}" --region "${REGION}" \
  --member "serviceAccount:${TRIGGER_SA}" --role roles/run.invoker --quiet >/dev/null

SCHED_FLAGS=(--location "${REGION}" --project "${PROJECT}"
             --schedule "0 3 * * *" --time-zone "Asia/Kolkata"
             --uri "https://run.googleapis.com/v2/projects/${PROJECT}/locations/${REGION}/jobs/${JOB}:run"
             --http-method POST --oauth-service-account-email "${TRIGGER_SA}")
if gcloud scheduler jobs describe atlas-backup-daily --location "${REGION}" \
     --project "${PROJECT}" >/dev/null 2>&1; then
  gcloud scheduler jobs update http atlas-backup-daily "${SCHED_FLAGS[@]}" --quiet >/dev/null
else
  echo "→ creating the daily 03:00 schedule"
  gcloud scheduler jobs create http atlas-backup-daily "${SCHED_FLAGS[@]}" --quiet >/dev/null
fi

echo "→ taking the first backup now (about a minute)"
gcloud run jobs execute "${JOB}" --project "${PROJECT}" --region "${REGION}" --wait --quiet
echo "done: bucket, Firestore daily backup, ${JOB} job, daily schedule, first backup taken"
