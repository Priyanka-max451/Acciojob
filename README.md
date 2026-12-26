# Twiggy Genie · Phase 2

FastAPI commerce and authenticated Streamable HTTP MCP on a single ASGI app.
PostgreSQL stores users, catalogue, conversations, quotes and orders. A Next.js workspace combines conversational discovery with menu browsing, an editable cart and simulated tracking.

**Start here for the web application** — [Genie setup, model configuration, stream protocol and browser tests](docs/GENIE.md). See the [desktop workspace](docs/screens/workspace.png) and [mobile checkout](docs/screens/mobile-preview.png).

## Local setup

Use Docker Desktop with Linux containers and Compose v2. In PowerShell from this folder run

```powershell
curl.exe -fsSL -o dataset.zip https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip
if (!(Test-Path .env)) { "POSTGRES_PASSWORD=$([guid]::NewGuid().ToString('N'))" | Set-Content -Encoding ascii .env }
docker compose up -d --build
docker compose logs api
curl.exe -fsS http://127.0.0.1:8000/ready
docker compose exec -T api python -m pytest -q -p no:cacheprovider
```

The first build downloads dependencies and startup verifies the archive before importing. Wait for application startup before checking readiness. Keep the same database password across restarts. `docker compose down` preserves the database volume. Never commit .env or the archive.

For native development use Python 3.13, a virtual environment, `python -m pip install -r requirements.txt` and a dedicated PostgreSQL 17 database. Set DATABASE_URL to `postgresql+psycopg://USER:PASSWORD@HOST:5432/DB`. Run `python migrate.py`, `python seed.py`, then `python -m uvicorn api:app --no-access-log`. Tests create and drop a random schema. Use a test database with CREATE SCHEMA rights. Run `python -m pytest -q` and `ruff check .`.

## Try it

Open [OpenAPI](http://127.0.0.1:8000/docs) for request shapes. The following PowerShell example uses the official evaluation contract.

```powershell
$root='http://127.0.0.1:8000'
$profile='{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":300}'
$auth=Invoke-RestMethod -Method Post -Uri "$root/api/eval/token" -ContentType application/json -Body $profile
$headers=@{Authorization="Bearer $($auth.token)"}
Invoke-RestMethod -Method Post -Headers $headers -Uri "$root/api/search_restaurants" -ContentType application/json -Body '{"max_total":300,"max_eta":30,"min_spice":3}'
```

Empty matches can be correct. Opening hours are enforced in India time even for evaluation accounts. [Connect an MCP client](docs/MCP.md).

For registered users POST /api/signup with email, password (12–128 characters) and a nested profile matching the evaluation input. POST /api/login takes email and password. Both return token. Send the bearer on all private calls. GET /api/profile restores the account and current address. PUT /api/profile replaces the profile. PUT /api/address accepts label, lat and lng. DELETE /api/address reverts to city estimates. POST /api/logout revokes this token. Use [checkout](http://127.0.0.1:8000/approve) to sign in and explicitly review a registered cart.

[Architecture](ARCHITECTURE.md) · [Audit](docs/DATASET_AUDIT.md) · [Security](SECURITY.md) · [Delivery status](IMPLEMENTATION_STATUS.md) · [AI assistance](AI_USAGE.md)

