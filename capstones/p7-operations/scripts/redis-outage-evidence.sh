#!/usr/bin/env bash
set -euo pipefail

# Run only against the disposable local P4 stack. Redis is restarted by the
# EXIT trap; the drill refuses to run without an explicit disposable-lab guard.
: "${P7_CONFIRM_DISPOSABLE:?Set P7_CONFIRM_DISPOSABLE=YES after verifying this is a disposable lab}"
[[ "$P7_CONFIRM_DISPOSABLE" == "YES" ]] || { echo "Refusing: P7_CONFIRM_DISPOSABLE must equal YES" >&2; exit 2; }
: "${P4_PROBE_URL:?Set P4_PROBE_URL to a representative application GET endpoint}"
: "${P4_READY_URL:?Set P4_READY_URL to the API readiness endpoint}"
compose_file="${P4_COMPOSE_FILE:-../p4-saas/docker-compose.yml}"
prom_url="${P7_PROMETHEUS_URL:-http://127.0.0.1:9095}"
duration="${P7_OUTAGE_DURATION_SECONDS:-30}"
interval="${P7_PROBE_INTERVAL_SECONDS:-1}"
evidence_dir="${P7_EVIDENCE_DIR:-../../docs/evidence/P7}"
[[ -f "$compose_file" ]] || { echo "Compose file not found: $compose_file" >&2; exit 2; }
[[ "$duration" =~ ^[0-9]+$ && "$duration" -ge 10 ]] || { echo "Duration must be an integer >= 10 seconds" >&2; exit 2; }
[[ "$interval" =~ ^[0-9]+$ && "$interval" -ge 1 ]] || { echo "Probe interval must be an integer >= 1 second" >&2; exit 2; }

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
out="$evidence_dir/redis-outage-$stamp"
mkdir -p "$out"
compose=(docker compose -f "$compose_file")

cleanup() {
  local rc=$?
  local recovered=0
  trap - EXIT INT TERM
  {
    printf 'redis_restart_attempt_utc=%s\n' "$(date -u +%FT%TZ)"
    "${compose[@]}" start redis
  } >>"$out/cleanup.log" 2>&1 || rc=1
  for attempt in $(seq 1 30); do
    if curl --fail --silent --show-error --max-time 2 "$P4_READY_URL" >/dev/null 2>&1; then
      printf 'readiness_recovered_utc=%s\n' "$(date -u +%FT%TZ)" >>"$out/cleanup.log"
      recovered=1
      break
    fi
    sleep 1
  done
  if (( recovered == 0 )); then
    echo "Readiness did not recover within 30 seconds after Redis restart." >>"$out/cleanup.log"
    rc=1
  fi
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

{
  printf 'drill_start_utc=%s\n' "$(date -u +%FT%TZ)"
  printf 'drill_start_epoch=%s\n' "$(date +%s)"
  printf 'probe_url=%s\n' "$P4_PROBE_URL"
  printf 'readiness_url=%s\n' "$P4_READY_URL"
  printf 'duration_seconds=%s\n' "$duration"
  printf 'interval_seconds=%s\n' "$interval"
  printf 'compose_file=%s\n' "$compose_file"
} | tee "$out/metadata.txt"

curl --fail --silent --show-error "$prom_url/api/v1/alerts" >"$out/alerts-before.json"
printf 'timestamp_utc,epoch_seconds,http_status,curl_exit,total_seconds\n' >"$out/probes.csv"

"${compose[@]}" stop redis | tee "$out/redis-stop.log"
start_epoch="$(date +%s)"
end_epoch=$((start_epoch + duration))
next_alert_epoch="$start_epoch"

while (( $(date +%s) < end_epoch )); do
  now_utc="$(date -u +%FT%TZ)"
  now_epoch="$(date +%s)"
  if result="$(curl --silent --show-error --max-time 5 -o /dev/null -w '%{http_code},%{time_total}' "$P4_PROBE_URL" 2>>"$out/probe-stderr.log")"; then
    curl_rc=0
  else
    curl_rc=$?
  fi
  if [[ -z "$result" ]]; then result="000,0"; fi
  printf '%s,%s,%s,%s,%s\n' "$now_utc" "$now_epoch" "${result%,*}" "$curl_rc" "${result#*,}" >>"$out/probes.csv"

  if (( now_epoch >= next_alert_epoch )); then
    printf '{"captured_at_utc":"%s","epoch_seconds":%s,"alerts":' "$now_utc" "$now_epoch" >>"$out/alerts-during.jsonl"
    if ! curl --fail --silent --show-error "$prom_url/api/v1/alerts" >>"$out/alerts-during.jsonl"; then
      printf 'null' >>"$out/alerts-during.jsonl"
    fi
    printf '}\n' >>"$out/alerts-during.jsonl"
    next_alert_epoch=$((now_epoch + 5))
  fi
  sleep "$interval"
done

curl --fail --silent --show-error "$prom_url/api/v1/alerts" >"$out/alerts-after.json"
printf 'drill_end_utc=%s\n' "$(date -u +%FT%TZ)" >>"$out/metadata.txt"
printf 'drill_end_epoch=%s\n' "$(date +%s)" >>"$out/metadata.txt"
echo "Evidence written to $out"
echo "Review probes.csv for request status/latency, alerts-during.jsonl for alert transitions, and cleanup.log for recovery time."
