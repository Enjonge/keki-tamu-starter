# Keki Tamu — starter project

Mama Keki's online cake shop: browse cakes, add them to a cart, and pay with a simulated M-Pesa. This is the starter project for the **Certificate in OPS & QA project manual**. The manual tells you what to do with it; this page tells you what's in it.

## What's inside

```
keki-tamu-starter/
├── docker-compose.yml     the shop: app, database (PostgreSQL) and Nginx
├── .env.example           settings the shop needs — copy to .env
├── app/                   the Keki Tamu web app (Python, FastAPI)
├── nginx/default.conf     Nginx, the shop's front door (Chapter 2)
├── monitoring/            Prometheus, Grafana and exporters (Chapter 3)
├── backup/                where your database backups go (Chapter 3)
└── scripts/healthcheck.sh one command to check the whole stack
```

## Before you start

Copy `.env.example` to `.env` and replace every `CHANGE_ME` with your own values. `.env` holds your passwords, so it stays on your server and is never committed — `.gitignore` already makes sure of that.

Everything else in Chapter 2 is yours to work out, with the manual's hint cards if you get stuck.

## Using the shop

| Address | What it is |
| --- | --- |
| `/` | The cake catalogue |
| `/cart` | The customer's cart and checkout |
| `/admin/orders` | Mama Keki's order book — user `mamakeki`, password `ADMIN_PASSWORD` from `.env` |
| `/health` | Health check — `200` when the app and database are fine |
| `/metrics` | Numbers for Prometheus |

The M-Pesa payment is pretend: any 4-digit PIN pays, and `0000` cancels.

## Monitoring (Chapter 3)

Start the shop first, then the monitoring stack:

```
docker compose -f monitoring/docker-compose.yml up -d
```

Grafana and Prometheus only listen on the server itself. Reach Grafana from your laptop through an SSH tunnel:

```
ssh -L 3000:localhost:3000 yourname@<your-server-ip>
```

Then open `http://localhost:3000`. The first login is `admin` / `admin`, and Grafana asks you to choose a new password. Prometheus is already connected as a data source.

| Job | What it measures |
| --- | --- |
| `shop` | Whether the shop answers through Nginx — `probe_success` is `1` when it does |
| `app` | Requests, errors and response times (`http_requests_total`, `http_request_duration_seconds`) |
| `node` | Your server's CPU, memory and disk |

## Health check

```
./scripts/healthcheck.sh
```

Checks every container, the database, the app and Nginx — and Prometheus and Grafana when monitoring is running.

## Releases

`v1.1` is a newer release of the shop, used in the Chapter 3 bonus exercise.
