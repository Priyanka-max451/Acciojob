# Twiggy Genie

A diner needs a meal that fits several conditions at once. An inexpensive recommendation can still arrive too late, conflict with an allergy, or exceed the budget when the quantity changes. Genie searches the supplied catalogue, keeps the active constraints during edits and checks the entire cart again before a simulated purchase.

[Web application](https://twiggy-genie-gilt-mu.vercel.app) · [API readiness](https://twiggy-genie-api-dusky.vercel.app/ready) · [MCP transport](https://twiggy-genie-api-dusky.vercel.app/mcp) · [Verification](IMPLEMENTATION_STATUS.md) · [Demo guide](docs/INTERVIEW_GUIDE.md)

**Production status, 27 December 2026.** The public sign-in page and API health endpoint load, but `/ready` returns HTTP 500 (`ProgrammingError`): production database initialization has not completed. `DATABASE_URL` is configured as a Vercel Hidden Secret, which the CLI cannot pull for local bootstrap. The release script supports a private local PowerShell prompt; finish bootstrap and release before relying on the live order flow. Use the local setup for a working demonstration meanwhile. MCP requires authenticated Streamable HTTP.

![Twiggy Genie showing restaurant results and the cart](docs/screens/workspace.png)

## How it works

```mermaid
flowchart LR
  Browser --> Web[Next.js and React]
  Web -->|Same-origin proxy| API[FastAPI]
  API -->|Stream events| Web
  API --> Genie[Conversation state machine]
  Genie -->|Discovery only| Model[Ollama or llama.cpp]
  Genie -->|Python SDK| MCP[Authenticated MCP]
  Client[External evaluator] --> MCP
  Client -->|REST| API
  API --> Service[Typed commerce service]
  MCP --> Service
  Service --> DB[(PostgreSQL)]
  Genie --> DB
```

1. Register or obtain an evaluation identity. The browser keeps its bearer in an HttpOnly cookie. The server associates each cart, conversation and order with its owner.
2. The planner proposes search fields from the request using the discovered MCP schema. Application code checks the literal evidence, enforces constraints and ranks eligible rows. An unavailable multiword dish can produce a clearly labeled alternative. The cart changes only after an explicit selection.
3. Review the exact price and ETA. A locked transaction checks the current quote and consent, writes immutable order lines and schedules tracking events. Cancel during the placed or accepted stage.

Try “Spicy vegetarian food under ₹300 within 30 minutes, no peanuts”, then “add the first” and “show my cart”. In Pune, try “10 paneer biryanis” and inspect the [alternative](docs/screens/alternative.png) before choosing. See [mobile review](docs/screens/mobile-preview.png), [extra approval](docs/screens/mobile-approval.png) and [tracking](docs/screens/mobile-tracking.png).

## Source map

|Location|Responsibility|
|---|---|
|[web/app](web/app), [web/tests](web/tests)|Next.js 16, React 19, TypeScript, Playwright and axe|
|[api.py](api.py), [contracts.py](contracts.py), [gateway.py](gateway.py)|Python 3.13, FastAPI, Pydantic and the MCP Python SDK|
|[agent.py](agent.py), [language.py](language.py), [provider.py](provider.py), [inference.py](inference.py)|Conversation policy, restricted model calls, fallback and optional CPU inference|
|[catalogue.py](catalogue.py), [safety.py](safety.py), [commerce.py](commerce.py)|Eligibility, ranking, cart, approval, fulfilment|
|[schema.sql](schema.sql), [integrity.sql](integrity.sql), [threads.sql](threads.sql)|PostgreSQL 17 tables, constraints and conversation state via SQLAlchemy and psycopg|
|[evals](evals), [deploy](deploy), [.github/workflows](.github/workflows)|Independent clients, evidence, release checks and CI|

## Local setup

```powershell
git clone https://github.com/Priyanka-max451/Acciojob.git
Set-Location Acciojob
```

Use Docker Desktop with Linux containers, Compose v2, Node 22.24, Ollama and Python 3.13. Start in the repository root in PowerShell.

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

## API and MCP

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

Run from the repository root with services running. Order-flow browser tests skip with a clear reason when no dishes are open for the test profile; run during restaurant hours for full order, approval and cancellation coverage. The SDK script provisions isolated users, places simulated orders and cancels them. The official conversations stop at review. Reports use synthetic data.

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

See [the measured results](evals/results/submission.md), [baseline](evals/results/baseline.md) and [scoring protocol](EVALUATION.md). All 53 backend tests and six local Chromium journeys passed. The direct SDK completed 46 calls across two users. Agent memory ranks previously delivered dishes, in-chat tracking follows scheduled events, and a bounded Romanized Hindi grammar supports discovery and edits. See [Hinglish](docs/screens/hinglish.png), [extra approval](docs/screens/mobile-approval.png) and [tracking](docs/screens/mobile-tracking.png).

This is single-restaurant simulated fulfilment. No payments, kitchen integration or cross-contact guarantee. ETA uses a city estimate when coordinates are missing. Preference parsing is incomplete and the local model may fall back to literal search. Voice and group ordering are outside this build. Codex assisted in implementation, testing and writing. Review [the disclosure](AI_USAGE.md).

For registered users POST /api/signup with email, password (12–128 characters) and a nested profile matching the evaluation input. POST /api/login takes email and password. Both return token. Send the bearer on all private calls. GET /api/profile restores the account and current address. PUT /api/profile replaces the profile. PUT /api/address accepts label, lat and lng. DELETE /api/address reverts to city estimates. POST /api/logout revokes this token. Use [checkout](http://127.0.0.1:8000/approve) to sign in and explicitly review a registered cart.

## Deployment

[The deployment guide](docs/DEPLOYMENT.md) covers the two Vercel projects, database bootstrap, environment variables and public smoke tests. The local score uses Qwen3 via Ollama. The hosted API uses a separately tested CPU model and its full conversation score is unknown.

[Architecture](ARCHITECTURE.md) · [Audit](docs/DATASET_AUDIT.md) · [Security](SECURITY.md) · [Delivery status](IMPLEMENTATION_STATUS.md) · [AI assistance](AI_USAGE.md)

