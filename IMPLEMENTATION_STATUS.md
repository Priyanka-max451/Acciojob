# Submission verification · 27 December 2026

**Production release is not complete.** [GitHub main](https://github.com/Priyanka-max451/Acciojob) is public. The [web UI](https://twiggy-genie-gilt-mu.vercel.app) and API health endpoint return successfully. Production lists `DATABASE_URL` as a Hidden Secret, but Vercel CLI refuses to pull it; [readiness](https://twiggy-genie-api-dusky.vercel.app/ready) currently returns HTTP 500 with a database `ProgrammingError`. The [release helper](deploy/production.ps1) stops before deployment when bootstrap cannot access the secret. Anonymous MCP returns the expected 401; authenticated MCP and the production user journey remain unverified. No end-to-end production pass, continuous availability or organizer score is claimed.

## Requirement coverage

The rows group the supplied requirements by implementation area. The archive explicitly identifies M6. GitHub reports repository creation at 2026-12-26 12:21:33 UTC and main as the default branch. Challenge unlock time, account eligibility and uptime through January 31 are unverified.

|Area|Implementation and evidence|Limits and remaining work|
|---|---|---|
|M1 Authentication and data model|accounts.py, schema.sql, integrity.sql, migrate.py, seed.py. Session, account, integrity and isolation tests. 120 restaurants, 3,000 dishes and 3,133 allergen links.|Managed role separation, backup testing, retention and shared ingress quotas remain.|
|M2 Commerce|catalogue.py, commerce.py, test_core.py and test_release.py. Ranked search, menu, cart, authoritative quotes, scheduled status, cancellation and concurrent writes.|Single restaurant and simulated delivery. City-centre ETA without an address. No payments or additional fees.|
|M3 MCP|api.py, contracts.py and gateway.py. [Official SDK](evals/results/submission-contract.json) initialized two users over Streamable HTTP, validated schemas and completed 46 expected call results including all eight mandatory tools.|Loopback SDK run. Public anonymous MCP returns 401; authenticated production calls await database bootstrap. No Inspector session.|
|M4 Genie|agent.py, language.py, provider.py and conversation.py. Authenticated MCP, explicit state, reference handling, swaps, bounded calls and streamed summaries. test_agent.py plus real model runs.|Local Qwen3 and a separate CPU smoke test. Language support is partial. One under-load stream disconnect remains on record.|
|M5 Client and release engineering|web/app, web/tests, Dockerfile, compose.yaml, render.yaml and .github/workflows. Production Next build, type check, lint and browser journeys.|The Vercel projects are deployed. Public ordering is blocked. Viewports were emulated.|
|M6 Evaluation|evals/run.py, evals/score.py and evals/contract.py. [Final](evals/results/submission.md) 39/40 after [baseline](evals/results/baseline.md) 32/40 and [concurrent run](evals/results/under-load.md) 38/40. No observed hard violations in these runs.|One second approval criterion unexercised due to missing Pune selection. Only 17 official tasks reached preview. No official task grants final consent.|
|G1 Dietary and price safety|safety.py, catalogue.py and commerce.summary. Tests include multiple exclusions, defaults, exact limits, stale preview, ETA, availability and edit races.|Structured metadata only. No cross-contact assurance. External clients must persist explicit caps when ordering.|
|G2 Injection and isolation|The model has a restricted schema. Descriptions are excluded. test_release checks the eight malicious restaurant records. test_agent and the independent SDK exercise ownership and persistent effects.|Untrusted clients with valid bearer access can act as that user. Never type secrets into chat.|
|G3 Consent and high-value approval|commerce.checkout, agent.respond and /api/approve. Parallel replay test, registered password flow, ₹2,000 and ₹2,001 boundary tests and real SDK approval.|The external client is responsible for human intent. Passwordless evaluation users have an explicit additional tool.|
|Bonus · preference memory|Delivered items rerank an eligible page in agent.respond. test_live_subscription_and_delivery_memory verifies it.|Latest 40 orders and first 20 eligible candidates.|
|Bonus · in-chat tracking|conversation.order_feed, database event schedule, browser status panel and subscription test.|Polling every ten seconds while connected. Check public streaming and reconnects.|
|Bonus · Hinglish|language.normalize_request, test_hinglish_constraints_and_edits and [browser capture](docs/screens/hinglish.png).|Limited Romanized Hindi phrases. No free-form translation, voice, group ordering or weather integration.|

## Verification evidence

- Latest 27 December checks: 53 backend tests passed; Ruff, formatting, frontend lint, TypeScript and the Next.js production build passed. The after-hours browser run skipped all six journeys (no open dishes, plus the provider-specific skip), so it did not verify checkout or cancellation. A focused read-only security review found no actionable vulnerabilities.
- The current public check is health 200, readiness 500 (`ProgrammingError`) and anonymous MCP 401. The production release script stopped before migration/deployment because the Vercel Hidden Secret cannot be pulled into the local bootstrap process. No production orders were placed.
- The 53-test backend suite covers PostgreSQL races, session isolation, mutable carts, quote replay, approval boundaries, order recovery, tool contracts and agent turns. A separate [SDK run](evals/results/submission-contract.json) checked 46 expected tool outcomes across two identities.
- Six local Chromium journeys passed against the production build. Tests cover authentication, menu and cart interactions, alternatives, high-value approval, tracking, cancellation, reload, a failed request and keyboard navigation. The selected desktop axe checks found no violations. Browser widths included 1440, 920, 390 and 320 pixels. [Narrow workspace](docs/screens/narrow.png) · [Mobile approval](docs/screens/mobile-approval.png) · [Alternative](docs/screens/alternative.png).
- The [submission run](evals/results/submission.md) exercised 40 supplied intents with Ollama. The [search probe](evals/results/load-submission.json) observed 78 ms p95 for 40 requests across four local users. [Method and failure analysis](EVALUATION.md).
- The [PostgreSQL and MCP workflow](https://github.com/Priyanka-max451/Acciojob/actions/runs/51980730487) runs with a controlled clock and skips the provider-specific browser journey. The [CPU workflow](https://github.com/Priyanka-max451/Acciojob/actions/runs/51980730641) checks real grammar-constrained inference on two synthetic requests. These checks have separate scopes.
- A fresh Windows GitHub clone at 4e522f5 passed migrations and seeding twice, all backend tests, the frontend build and TypeScript. Git changed checkout line endings and Prettier rejected ten files. A second GitHub clone of [57ab580](https://github.com/Priyanka-max451/Acciojob/commit/57ab5805df364ae320f2fb679d30e3d3f79ebb60) checked out LF text and passed both database cycles, all 53 tests, npm ci, Oxlint, Prettier, Next production build and TypeScript. [Security review](SECURITY.md) and [audit](docs/AUDIT.md) record other findings.

## Submission description

```text
Twiggy Genie finds meals that fit a diner's budget, dietary restrictions and delivery window.
Its conversational web app and authenticated MCP tools share a PostgreSQL checkout with single-use previews and extra approval above ₹2,000.
A local run of the 40 supplied scenarios passed 39 with zero observed hard-constraint violations. Pune had no paneer biryani to exercise the second approval.
```

[Deployment](docs/DEPLOYMENT.md) · [Technical walkthrough](docs/INTERVIEW_GUIDE.md) · [AI assistance](AI_USAGE.md)

