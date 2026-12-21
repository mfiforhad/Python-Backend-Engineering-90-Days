#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
upstream_file="$p4_dir/nginx/active-upstream.conf"
compose=(docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml")
api_url="${P4_API_URL:-http://127.0.0.1:8004}"
active=$(sed -n 's/^server \([a-z-]*\):8000;$/\1/p' "$upstream_file")
case "$active" in
  api) previous=api-green ;;
  api-green) previous=api ;;
  *) echo "Unknown active upstream: $active" >&2; exit 2 ;;
esac
"${compose[@]}" exec -T "$previous" python -c \
  "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/readyz')"
printf 'server %s:8000;\n' "$previous" > "$upstream_file"
"${compose[@]}" exec -T nginx nginx -t
"${compose[@]}" exec -T nginx nginx -s reload
curl --fail --silent --show-error "$api_url/readyz"
echo "Rollback complete: $active -> $previous"
