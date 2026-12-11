# Keki Tamu Alerting Rules

## 1. Shop Down (`probe_success{job="shop"} < 1`)
- **Threshold:** `< 1` (evaluated every 10s)
- **Why this number:** Blackbox exporter returns `1` when `http://nginx/health` responds with HTTP 2xx and `0` on any failure or timeout, so any value below `1` means customers cannot reach Mama Keki's shop right now.

## 2. High Shop Error Rate (`sum(rate(http_requests_total{job="app",status=~"4..|5.."}[1m])) > 0.2`)
- **Threshold:** `> 0.2` errors/sec (more than 12 HTTP errors per minute)
- **Why this number:** Normal background bot traffic stays well below 0.2 errors/sec, so crossing 0.2 errors/sec signals either a broken checkout/menu link or active abuse affecting real customers.
