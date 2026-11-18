#!/usr/bin/env bash
# Is Keki Tamu healthy? Run from anywhere: ./scripts/healthcheck.sh
set -u
cd "$(dirname "$0")/.." || exit 1

passed=0
failed=0

check() {
  local name=$1
  shift
  if "$@" >/dev/null 2>&1; then
    printf '  ok    %s\n' "$name"
    passed=$((passed + 1))
  else
    printf '  FAIL  %s\n' "$name"
    failed=$((failed + 1))
  fi
}

running() {
  docker compose "$@" ps --status running --services 2>/dev/null
}

echo "Keki Tamu"
for service in db app nginx; do
  check "$service container is running" grep -qx "$service" <<<"$(running)"
done
# shellcheck disable=SC2016  # expanded inside the db container
check "database accepts connections" docker compose exec -T db sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
check "app answers /health" docker compose exec -T app python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=3)"
check "shop answers through Nginx on port 80" curl -fsS --max-time 5 http://localhost/health

if grep -qx prometheus <<<"$(running -f monitoring/docker-compose.yml)"; then
  echo "Monitoring"
  check "Prometheus is ready" curl -fsS --max-time 5 http://localhost:9090/-/ready
  check "Grafana is up" curl -fsS --max-time 5 http://localhost:3000/api/health
  check "Prometheus can see the shop" sh -c "curl -fsS --max-time 5 'http://localhost:9090/api/v1/query?query=probe_success%7Bjob%3D%22shop%22%7D' | grep -q '\"1\"\]'"
fi

echo
echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
