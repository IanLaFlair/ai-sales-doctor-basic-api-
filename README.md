# Lead Management API — Backend (FastAPI)

A small FastAPI service for managing sales leads. In-memory store (no DB),
with a **deterministic mock enrichment** that actually runs. Built for the
AI Sales Doctor take-home (Basic exercise, backend half).

## Files

- `main.py` — app, endpoints, CORS, the `enrich_lead()` function.
- `models.py` — Pydantic v2 models (`LeadCreate`, `Lead`, `BulkEnrichRequest`).
- `seed.py` — 7 seed leads (a few with blanks for Enrich to fill).
- `requirements.txt` — `fastapi`, `uvicorn[standard]`, `pydantic`.
- `test_smoke.py` — tiny pytest covering acceptance criteria 1–4.

## Endpoints

| Method | Path | Behavior |
|---|---|---|
| GET  | `/health` | `{ "ok": true }` |
| GET  | `/leads` | List all. Optional `?industry=` & `?headcount=` filters (AND). |
| POST | `/leads` | Add one lead **or** a list. Validates → `422` on bad input. |
| POST | `/leads/{id}/enrich` | Enrich one lead. `404` if id unknown. |
| POST | `/leads/enrich` | Bulk: body `{ "leadIds": [...] }`. |

**Filters:**
- `?industry=Fintech` — case-insensitive exact match.
- `?headcount=100` — leads with `headcount >= 100`; **null headcount excluded**.
- Both present → AND.

## Run locally

```bash
cd server
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Verify:

```bash
curl http://localhost:8000/leads
```

### Config (env)

| Var | Default | Notes |
|---|---|---|
| `ALLOWED_ORIGINS` | `*` | Comma-separated origins. In prod: `https://basic.<DOMAIN>`. |
| `HOST` | `0.0.0.0` | Set to `127.0.0.1` on the VPS (Caddy reaches it locally). |
| `PORT` | `8000` | |

## Smoke test

```bash
cd server
source .venv/bin/activate
pip install pytest httpx
pytest -q
```

Or with curl (server running on :8000):

```bash
curl http://localhost:8000/leads                              # 1: 7 seeds
curl -X POST http://localhost:8000/leads \
  -H 'Content-Type: application/json' \
  -d '{"name":"A","company":"B","phone":"x","email":"a@b.co"}' # 2: 201
curl -X POST http://localhost:8000/leads \
  -H 'Content-Type: application/json' -d '{"name":"A"}'        # 2: 422
curl "http://localhost:8000/leads?industry=Fintech&headcount=100" # 3
curl -X POST http://localhost:8000/leads/f6a7b8c9/enrich       # 4
curl -X POST http://localhost:8000/leads/enrich \
  -H 'Content-Type: application/json' \
  -d '{"leadIds":["f6a7b8c9","a7b8c9d0"]}'                     # 4: bulk
```

## Deploy on VPS (pm2 + Caddy reverse proxy)

OVH VPS, Ubuntu, public IP `15.235.207.188`. App runs under **pm2**, bound to
**localhost only**, and is exposed via the existing **Caddy-in-Docker** at
`basic-api.<DOMAIN>` (HTTPS terminated by Caddy).

```bash
# on the VPS, in ~/app
sudo apt update && sudo apt install -y python3 python3-venv
git clone <repo> ~/app/sales-basic-be && cd ~/app/sales-basic-be/server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# run under pm2, bound to localhost only (Caddy reaches it):
HOST=127.0.0.1 PORT=8000 ALLOWED_ORIGINS=https://basic.<DOMAIN> \
pm2 start ".venv/bin/uvicorn" --name basic-be --interpreter none -- \
  main:app --host 127.0.0.1 --port 8000

pm2 save
pm2 startup    # follow the printed command so it survives reboot
```

### Caddy (in `~/infra`, Docker)

Caddy runs in a container, so it reaches the host-bound port via the host
gateway. Ensure the compose service has:

```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```

Add a block to the Caddyfile:

```
basic-api.<DOMAIN> {
    reverse_proxy host.docker.internal:8000
}
```

Reload Caddy (adjust compose file / service name to your setup):

```bash
docker compose -f ~/infra/docker-compose.yml exec caddy \
  caddy reload --config /etc/caddy/Caddyfile
```

- **No `ufw allow 8000`** — the port stays private; only 80/443 (Caddy) are public.
- DNS: A record `basic-api.<DOMAIN>` → `15.235.207.188` (or wildcard `*.<DOMAIN>`).
- Verify: `curl https://basic-api.<DOMAIN>/leads`.
- The frontend points `VITE_API_URL` at `https://basic-api.<DOMAIN>`.
```
