# Keki Tamu Incident Runbook

## 1. The site shows 502 Bad Gateway
- **Symptom:** Browser shows `502 Bad Gateway` (Nginx is up, but cannot reach the Python app).
- **How I confirm it:**
  ```bash
  curl -I http://localhost
  docker ps -a --filter "name=keki-tamu-app-1"
  ```
- **Likely causes:** `keki-tamu-app-1` crashed, stopped, or is still booting up after a deploy.
- **Fix:**
  ```bash
  docker logs --tail 30 keki-tamu-app-1
  docker compose up -d app
  ```
- **How I check it's fixed:**
  ```bash
  ./scripts/healthcheck.sh
  curl -I http://localhost
  ```
  *(Expected: `app answers /health` shows `ok` and `curl` returns `HTTP/1.1 200 OK`.)*

---

## 2. The site doesn't load at all
- **Symptom:** Browser hangs, times out, or shows `ERR_CONNECTION_REFUSED` on port 80.
- **How I confirm it:**
  ```bash
  docker ps -a --filter "name=keki-tamu-nginx-1"
  sudo ss -tulpn | grep :80
  sudo ufw status
  ```
- **Likely causes:** `keki-tamu-nginx-1` is stopped, Nginx has a broken config, or UFW firewall is blocking port 80.
- **Fix:**
  ```bash
  docker compose up -d nginx
  docker exec keki-tamu-nginx-1 nginx -t
  sudo ufw allow 80/tcp
  ```
- **How I check it's fixed:**
  ```bash
  ./scripts/healthcheck.sh
  curl -I http://localhost
  ```
  *(Expected: `shop answers through Nginx on port 80` shows `ok` and `curl` returns `HTTP/1.1 200 OK`.)*

---

## 3. The app can't connect to the database
- **Symptom:** `/health` fails or app logs show `connection refused` / `could not connect to server` for Postgres.
- **How I confirm it:**
  ```bash
  docker ps -a --filter "name=keki-tamu-db-1"
  docker logs --tail 30 keki-tamu-app-1
  docker exec keki-tamu-db-1 pg_isready -U keki -d keki
  ```
- **Likely causes:** `keki-tamu-db-1` stopped/crashed, or `DATABASE_URL` / `POSTGRES_PASSWORD` in `.env` does not match the database.
- **Fix:**
  ```bash
  docker compose up -d db
  docker compose restart app
  ```
- **How I check it's fixed:**
  ```bash
  docker exec keki-tamu-db-1 pg_isready -U keki -d keki
  ./scripts/healthcheck.sh
  ```
  *(Expected: `accepting connections` and `9 passed, 0 failed`.)*

---

## 4. The disk is full
- **Symptom:** Containers fail to write logs/data, `pg_dump` fails, or Grafana disk panel hits ~100%.
- **How I confirm it:**
  ```bash
  df -h /
  sudo du -sh /var/lib/docker/* /home/femmyann/backups/keki-tamu/* 2>/dev/null
  ```
- **Likely causes:** Unused Docker images/build cache built up, or old backups/large log files filled `/`.
- **Fix:**
  ```bash
  docker system prune -af
  ls -1t /home/femmyann/backups/keki-tamu/keki_*.sql.gz | tail -n +8 | xargs -r rm -f
  ```
- **How I check it's fixed:**
  ```bash
  df -h /
  ./scripts/healthcheck.sh
  ```
  *(Expected: `Use%` on `/` drops safely below 80% and all 9 health checks pass.)*

---

## 5. The site is up but very slow
- **Symptom:** Pages take several seconds to load, or Grafana shows high latency / CPU / memory spikes.
- **How I confirm it:**
  ```bash
  curl -w "Time: %{time_total}s\n" -o /dev/null -s http://localhost/
  docker stats --no-stream
  top -bn1 | head -n 12
  ```
- **Likely causes:** High CPU/RAM usage by a runaway container, heavy traffic/bot flood on Nginx, or database lock/slow query.
- **Fix:**
  ```bash
  docker logs --tail 50 keki-tamu-nginx-1
  docker compose restart app db
  ```
- **How I check it's fixed:**
  ```bash
  curl -w "Time: %{time_total}s\n" -o /dev/null -s http://localhost/
  ./scripts/healthcheck.sh
  ```
  *(Expected: Total response time returns under `0.2s` and `./scripts/healthcheck.sh` passes.)*
