# Twiggy Genie verification

## Phase 2 · 26 December 2026

The web client, conversational agent and authenticated commerce tools run locally. The agent discovers the remote tools over Streamable HTTP, submits a constrained search proposal to Ollama, executes validated calls with the current bearer and streams user-facing results. Only application code resolves approval. Registered orders over ₹2,000 need a separate password step.

|Check|Result|
|---|---|
|PostgreSQL 17 and official MCP client, Linux Compose|43 passed in 65.59 seconds. Includes the original Phase 1 regressions, the parallel order race, thread isolation, stale approvals, profile restrictions, high-value approval, model outage, delivery memory, reconnection, bounded handshake retry and Hinglish edits.|
|Chromium against production Next.js and live local API|4 passed in 1.9 minutes. Desktop registration, login, restoration, food selection, edits, approval, live tracking and cancellation. Mobile menu, stale preview rejection and password approval. Tablet model trace, actual recommendations and empty results. Hinglish discovery, quantity and swap.|
|Accessibility and layout|The desktop workspace recorded zero violations from the tested axe WCAG 2 A/AA and 2.1 A/AA tags. Browser checks covered horizontal overflow at 1440×950, 920×850 and 390×844. No certification or manual screen reader test is claimed.|
|Next.js 16.5.3, React 19.3.1 and TypeScript 5.9.3|Strict type check and production webpack build passed with project-local Node 22.24.0.|
|Python style|Ruff check and format checks passed for 19 Python files.|
|Model|Qwen3 0.6B served by local Ollama with tool calling enabled. One live trace for South Indian food under ₹300 recorded 252 tokens and 19 matching dishes. This is a single observation, not a benchmark.|

### Verification artifacts

[Landing](docs/screens/landing.png) · [Workspace](docs/screens/workspace.png) · [Recommendations](docs/screens/recommendations.png) · [Checkout](docs/screens/checkout.png) · [Tablet tool trace](docs/screens/tablet.png) · [Mobile extra approval](docs/screens/mobile-approval.png) · [Mobile tracking](docs/screens/mobile-tracking.png) · [Hinglish edit](docs/screens/hinglish.png)

Earlier runs caught a stale-cart race, a default-limit reset bug, a connection failure before cancellation and a search that treated preference words as names. The fix waits for synchronized state, omits inactive defaults, retries MCP setup once before any action, and filters proposals. A new browser assertion requires recommendations as well as a tool call. The Hinglish test explicitly resets the initial ₹300 cap before the higher-priced quantity and replacement checks.

### Operating limits

* Use [the setup guide](docs/GENIE.md) to run the stack, test it and configure a provider. The optional hosted provider adapter has no live cloud test. The tested path uses local Ollama. Model proposals can be incomplete. The interface identifies keyword fallback and validates orders independently.
* Discovery and ordering use actual opening hours. A city-only address yields a documented estimate. This is simulated fulfilment with no payments, GPS or restaurant integration.
* Approval IDs are private to the server-side conversation. Third-party MCP clients remain responsible for asking their users. Stopping a stream detaches the listener and already accepted operations can finish. The next connection restores persistent state.
* No public deployment or hosted CI run was performed. This directory has no Git remote. Voice, group ordering, weather and time-of-day personalization are outside this verified build. Speech recognition was detectable in Chromium but there were no browser speech voices and no real microphone journey was verified.

## Phase 1 verification (historical)

Local engineering verification on 24 December 2026 in the supplied Windows workspace.

|Check|Result|
|---|---|
|Official v1 archive|README, JSON, CSV and 40 intents reviewed. 120 restaurants, 3,000 dishes and 3,133 dish-allergen links verified.|
|Native Windows, Python 3.13.9, PostgreSQL 17 in Docker|30 passed, 0 failed in 28.69 s on final native run.|
|Linux Compose clean build and startup|Imported 120 restaurants and 3,000 dishes. GET /ready returned HTTP 200 and ok true.|
|Same pytest suite inside Compose|30 passed, 0 failed in 24.53 s.|
|Protocol|Official mcp 1.30.0 clients over loopback Streamable HTTP, concurrent isolated users, initialization, discovery, validation, all eight required calls and persistent cancellation.|
|Checkout|Six threads with the same token and quote produced one persisted order and five replay rejections. Price and availability changes, profile changes, additional approval, ownership, expiry, immutable snapshots and fresh-process tracking exercised.|
|Dependencies and style|Native pip check and Ruff lint and formatting checks passed. Compose build includes pip check.|

The tests use an isolated PostgreSQL schema and a controlled local time for predictable menus. Real service time uses Asia/Kolkata. Test runtimes are observations, not performance benchmarks. Temporary verification containers and credentials were removed. Use README.md for a fresh local launch.

## Boundaries

* No Git repository or associated remote was present. No creation date or challenge unlock eligibility could be verified. No publication, commits, hosted CI run or external TLS deployment occurred. The included CI workflow runs the PostgreSQL suite on GitHub.
* The browser approval workflow has HTTP tests for login, password re-entry and order placement. No browser automation was run. The complete conversational assistant, Next.js experience and end-to-end natural-language scoring are outside this core phase.
* PostgreSQL migrations use versioned SQL executed through SQLAlchemy sessions. Deployment requires operator-managed host, TLS, credentials, role separation, quotas and retention. See SECURITY.md. The time-based order simulator does not contact restaurants or charge customers.
* Profile budgets rank results. Explicit caps and temporary constraints need to be passed through restrict_cart or add_to_cart. Human consent for third-party tools is a client responsibility. Structured allergen metadata does not establish absence of cross-contact.

