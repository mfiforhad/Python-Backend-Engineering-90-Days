#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
upstream_file="$p4_dir/nginx/active-upstream.conf"
compose=(docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml")
api_url="${P4_API_URL:-http://127.0.0.1:8004}"
[[ -f "$env_file" && -f "$upstream_file" ]] || { echo "P4 stack/env/upstream file missing" >&2; exit 2; }

old_service=$(sed -n 's/^server \([a-z-]*\):8000;$/\1/p' "$upstream_file")
case "$old_service" in
  api) new_service=api-green ;;
  api-green) new_service=api ;;
  *) echo "Unknown active upstream: $old_service" >&2; exit 2 ;;
esac

echo "Building inactive slot: $new_service"
"${compose[@]}" build "$new_service"
"${compose[@]}" up -d --no-deps --force-recreate "$new_service"
ready=0
for attempt in $(seq 1 60); do
  if "${compose[@]}" exec -T "$new_service" python -c \
    "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/readyz')"; then
    ready=1
    break
  fi
  sleep 2
done
[[ "$ready" == "1" ]] || { echo "Inactive slot failed readiness; leaving $old_service active." >&2; exit 1; }

printf 'server %s:8000;\n' "$new_service" > "$upstream_file"
if ! "${compose[@]}" exec -T nginx nginx -t || ! "${compose[@]}" exec -T nginx nginx -s reload; then
  printf 'server %s:8000;\n' "$old_service" > "$upstream_file"
  "${compose[@]}" exec -T nginx nginx -s reload
  echo "Nginx switch failed; restored $old_service." >&2
  exit 1
fi
if ! curl --fail --silent --show-error "$api_url/readyz"; then
  printf 'server %s:8000;\n' "$old_service" > "$upstream_file"
  "${compose[@]}" exec -T nginx nginx -s reload
  echo "Post-switch probe failed; rolled back to $old_service." >&2
  exit 1
fi
echo "Blue-green switch complete: $old_service -> $new_service. Keep the old slot for rollback."
