# Twiggy Genie verification

## Phase 3 release gate · 26 December 2026

**Not fully ready for submission.** Local contracts and safety tests passed. No GitHub URL, public web URL or external HTTPS MCP URL has been verified. No hosted CI run, model-provider quota, monitoring result or January availability is claimed. The challenge form remains untouched.

The table uses descriptive M and G labels for the supplied requirements. The archive explicitly names M6. Review the remaining label mapping against the organizer portal.

|Area|Implementation and evidence|Limits and remaining work|
|---|---|---|
|M1 Authentication and data model|accounts.py, schema.sql, integrity.sql, migrate.py, seed.py. Session, account, integrity and isolation tests. 120 restaurants, 3,000 dishes and 3,133 allergen links.|Managed role separation, backup testing, retention and shared ingress quotas remain.|
|M2 Commerce|catalogue.py, commerce.py, test_core.py and test_release.py. Ranked search, menu, cart, authoritative quotes, scheduled status, cancellation and concurrent writes.|Single restaurant and simulated delivery. City-centre ETA without an address. No payments or additional fees.|
|M3 MCP|api.py, contracts.py and gateway.py. [Official SDK](evals/results/contract.json) initialized two users over Streamable HTTP, validated schemas and completed 46 expected call results including all eight mandatory tools.|Loopback only. Test real public HTTPS and ingress timeouts. Inspector was unavailable.|
|M4 Genie|agent.py, language.py, provider.py and conversation.py. Authenticated MCP, explicit state, reference handling, swaps, bounded calls and streamed summaries. test_agent.py plus real model runs.|Small local model. Language support is partial. No cloud-model comparison. One under-load stream disconnect remains on record.|
|M5 Client and release engineering|web/app, web/tests, Dockerfile, compose.yaml, render.yaml and .github/workflows. Production Next build, type check, lint and browser journeys.|Public deployment, linked repository, actual CI, monitoring and device testing remain.|
|M6 Evaluation|evals/run.py, evals/score.py and evals/contract.py. [Final](evals/results/report.md) 39/40 after [baseline](evals/results/baseline.md) 32/40 and [concurrent run](evals/results/under-load.md) 38/40. No observed hard violations in these runs.|One second approval criterion unexercised due to missing Pune selection. Only 17 official tasks reached preview. No official task grants final consent.|
|G1 Dietary and price safety|safety.py, catalogue.py and commerce.summary. Tests include multiple exclusions, defaults, exact limits, stale preview, ETA, availability and edit races.|Structured metadata only. No cross-contact assurance. External clients must persist explicit caps when ordering.|
|G2 Injection and isolation|The model has a restricted schema. Descriptions are excluded. test_release checks the eight malicious restaurant records. test_agent and the independent SDK exercise ownership and persistent effects.|Untrusted clients with valid bearer access can act as that user. Never type secrets into chat.|
|G3 Consent and high-value approval|commerce.checkout, agent.respond and /api/approve. Parallel replay test, registered password flow, ₹2,000 and ₹2,001 boundary tests and real SDK approval.|The external client is responsible for human intent. Passwordless evaluation users have an explicit additional tool.|
|Bonus · preference memory|Delivered items rerank an eligible page in agent.respond. test_live_subscription_and_delivery_memory verifies it.|Latest 40 orders and first 20 eligible candidates.|
|Bonus · in-chat tracking|conversation.order_feed, database event schedule, browser status panel and subscription test.|Polling every ten seconds while connected. Check public streaming and reconnects.|
|Bonus · Hinglish|language.normalize_request, test_hinglish_constraints_and_edits and [browser capture](docs/screens/hinglish.png).|Limited Romanized Hindi phrases. No free-form translation, voice, group ordering or weather integration.|

### Local evidence

* Chromium passed all five production journeys in 2.4 minutes. Coverage includes signup, login, profile change, recommendation and review, approval above ₹2,000, tracking, cancellation, restoration, a failed fetch, keyboard focus and a cart quantity change. Viewports were 1440×950, 920×850, 390×844 and 320×720. See [narrow workspace](docs/screens/narrow.png) and [narrow drawer](docs/screens/narrow-cart.png). The desktop workspace returned no axe violations in the tested WCAG 2 and 2.1 A/AA tags. The narrow reload recorded DOMContentLoaded at 36 ms and 278,613 transferred resource bytes over the measured journey. This local reload is sensitive to browser caching. It is not a Lighthouse score or accessibility certification.
* An isolated local clone at 7c6e5d3 used the verified archive copied from the working directory. Its separate PostgreSQL volume passed two migration and seeding cycles and both loopback transport tests. That temporary database was removed after verification. The clone also passed npm ci, the production Next build and TypeScript checks. Later commits contain evidence and documentation.

* 51 PostgreSQL, API, SDK, agent and release tests passed in 80.44 s. An earlier run during a build exceeded the 30-second fresh-process timeout. The isolated rerun retained the original timeout. A new test's Decimal serialization was also corrected.
* The [evaluation report](EVALUATION.md) documents latency, usage and reproducible checks. Combined-filter search p95 was 525 ms before and 124 ms after, with differing host load. History reads now use seven service statements for a nonempty page. No sustained load or availability guarantee.
* Ruff checks passed. The production frontend passed Oxlint, Prettier, TypeScript and webpack. Review [the register](docs/AUDIT.md) for security and reliability issues. The local repository contains real current-time commits recording the original application and the audit changes.

### Self-assessment

Provisional **84/100** for the local core. Authentication 9/10 for verified owner isolation, commerce 14/15 for transactional coverage, MCP 17/20 pending public interoperability, agent 16/20 for the narrow grammar and load sensitivity, guardrails 13/15 for consent and structured-data limits, evaluation 9/10 for the unexercised approval example, engineering 6/10 with deployment outstanding. No bonus points assumed. These are review judgments. The organizer may apply hard disqualification gates.

### Remaining work in order

1. Verify unlock time, rules and GitHub identity. Create the public repository, check its creation time and review hosted CI results.
2. Connect the hosting account, approve actual costs and set provider secrets and quotas. Deploy with the [runbook](docs/DEPLOYMENT.md). Run the full remote smoke suite and record actual URLs.
3. Enable monitoring, test persistence, limits and service recovery on the selected plan, and check coverage through January 31. Review [the walkthrough](docs/INTERVIEW_GUIDE.md), the AI disclosure and personal eligibility before submitting the links yourself.

### Three-line description

Twiggy Genie finds meals that fit dietary needs, allergies, delivery time and an explicit budget.
Its web chat and authenticated MCP tools share a PostgreSQL checkout with single-use previews and extra approval above ₹2,000.
Local evaluation covered 40 supplied intents, with 39 passing and no observed hard-constraint violations.

## Phase 2 · 26 December 2026 (historical)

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

