# Twiggy Genie

Choose a meal that fits a real menu, a delivery deadline, allergies and a budget. Genie proposes options, keeps edits in a persistent cart and asks before placing a simulated order. The same checkout rules protect direct MCP clients.

**Local release candidate.** No verified GitHub, public application or remote MCP URL is available. See the [release gate](IMPLEMENTATION_STATUS.md), [audit register](docs/AUDIT.md), [deployment and public smoke checks](docs/DEPLOYMENT.md) and [technical walkthrough](docs/INTERVIEW_GUIDE.md).

![Genie workspace](docs/screens/workspace.png)

FastAPI commerce and authenticated Streamable HTTP MCP on a single ASGI app.
PostgreSQL stores users, catalogue, conversations, quotes and orders. A Next.js workspace combines conversational discovery with menu browsing, an editable cart and simulated tracking.

**Start here for the web application** — [Genie setup, model configuration, stream protocol and browser tests](docs/GENIE.md). See the [desktop workspace](docs/screens/workspace.png) and [mobile checkout](docs/screens/mobile-preview.png).

## Local setup

Use Docker Desktop with Linux containers, Compose v2, Node 22.24, Ollama and Python 3.13 for the external clients. In PowerShell from this folder run

```powershell
curl.exe -fsSL -o dataset.zip https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip
$config=Join-Path $env:LOCALAPPDATA 'TwiggyGenie'
New-Item -ItemType Directory -Force -Path $config | Out-Null
$env:COMPOSE_ENV_FILES=Join-Path $config 'compose.env'
if (!(Test-Path $env:COMPOSE_ENV_FILES)) { "POSTGRES_PASSWORD=$([guid]::NewGuid().ToString('N'))" | Set-Content -Encoding ascii $env:COMPOSE_ENV_FILES }
ollama pull qwen3:0.6b
docker compose up -d --build
curl.exe -fsS --retry 30 --retry-all-errors --retry-delay 3 http://127.0.0.1:8000/ready
docker compose exec -T api python -m pytest -q -p no:cacheprovider
Set-Location web
npm.cmd ci
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1
```

Open [the local app](http://127.0.0.1:3000) and create a test account. The local MCP endpoint is `http://127.0.0.1:8000/mcp`. The first start migrates PostgreSQL and checks the archive hash, JSON and CSV before import. In a new shell set `$env:COMPOSE_ENV_FILES=Join-Path $env:LOCALAPPDATA 'TwiggyGenie\compose.env'` again before Compose commands. Retain this file across restarts. `docker compose down` preserves the volume. See [.env.example](.env.example) for supported variables. Never commit credentials or the archive.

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

|Mandatory MCP tool|Purpose|
|---|---|
|search_restaurants|Rank compatible dishes using city, dietary, spice, time, price and rating filters.|
|get_menu|Browse one restaurant with the same policy.|
|add_to_cart|Increment an item. Include explicit constraints here or call restrict_cart first.|
|view_cart|Inspect quantities, prices, violations, ETA and version.|
|preview_order|Validate and create a five-minute owner-bound confirmation.|
|place_order|Consume that confirmation once after explicit consent.|
|track_order|Read purchased lines and due events.|
|cancel_order|Cancel a placed or accepted order.|

A search alone has no side effects. The profile budget influences ranking. A hard order ceiling must be supplied explicitly. Edits preserve active limits. A cart, address, profile or price change requires a fresh preview. Above ₹2,000 ask again. Evaluation clients call approve_high_value with that confirmation. Registered clients use separate password verification. Actual consent is the external client's responsibility.

## Evidence and reproduction

The local Qwen3 0.6B run scored **39/40** after **32/40** at baseline. The evaluator verified 17 selections, 17 no-match outcomes and six clarifications. It counted the Pune order as failed because no paneer biryani was available to exercise extra approval. It observed zero hard-constraint violations. This is a project-run measurement. [See the full breakdown](EVALUATION.md).

Run from the repository root with services running and restaurants open. The SDK script provisions isolated users, places simulated orders and cancels them. The official conversations stop at review. Reports use synthetic data.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m evals.contract
.\.venv\Scripts\python.exe -m evals.run --name reproduction
.\.venv\Scripts\python.exe -m evals.score reproduction
Set-Location web
npm.cmd run lint
npm.cmd run check
npx.cmd playwright install chromium
npm.cmd test -- --reporter=line
```

See [the measured results](evals/results/report.md), [baseline](evals/results/baseline.md) and [scoring protocol](EVALUATION.md). The local 51-test PostgreSQL suite passed. The direct SDK completed 46 calls across two users. Agent memory ranks previously delivered dishes, in-chat tracking follows scheduled events, and a bounded Romanized Hindi grammar supports discovery and edits. See [Hinglish](docs/screens/hinglish.png), [extra approval](docs/screens/mobile-approval.png) and [tracking](docs/screens/mobile-tracking.png).

This is single-restaurant simulated fulfilment. No payments, kitchen integration or cross-contact guarantee. ETA uses a city estimate when coordinates are missing. Preference parsing is incomplete and the local model may fall back to literal search. Future priorities include hosting verification, sustained load and retention testing, model comparison and targeted coverage of negations. Voice and group ordering are outside this build. Codex assisted in implementation, testing and writing. Review [the disclosure](AI_USAGE.md).

For registered users POST /api/signup with email, password (12–128 characters) and a nested profile matching the evaluation input. POST /api/login takes email and password. Both return token. Send the bearer on all private calls. GET /api/profile restores the account and current address. PUT /api/profile replaces the profile. PUT /api/address accepts label, lat and lng. DELETE /api/address reverts to city estimates. POST /api/logout revokes this token. Use [checkout](http://127.0.0.1:8000/approve) to sign in and explicitly review a registered cart.

[Architecture](ARCHITECTURE.md) · [Audit](docs/DATASET_AUDIT.md) · [Security](SECURITY.md) · [Delivery status](IMPLEMENTATION_STATUS.md) · [AI assistance](AI_USAGE.md)

