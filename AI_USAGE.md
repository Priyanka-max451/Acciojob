# AI assistance

## Browser-test correction · 26 December 2026

Copilot diagnosed after-hours browser failures: the workspace correctly omits cuisine suggestions when no menu dishes are open, while tests required a suggestion tile. It updated browser checks to assert the always-available menu action and to skip order-dependent scenarios only when the authenticated profile has no open dishes. Production deployment settings and data were not changed.

## Production bootstrap correction · 27 December 2026

Copilot found that Vercel prevents `vercel env run` from pulling a Hidden Secret, so the documented release script could not initialize the production schema. It updated the script to accept a locally supplied DATABASE_URL only during bootstrap, clear it before deployment, and documented a hidden PowerShell prompt. No connection string or credential was read or recorded by Copilot.

The release checks also exposed an existing Ruff F811 warning on a pytest-injected fixture; Copilot marked that intentional name binding explicitly. A focused read-only security review of the release and authentication paths found no actionable vulnerabilities.

## Submission pass · 26 December 2026

Codex also ran the hosted CPU adapter against an isolated local PostgreSQL instance during controlled restaurant hours. That run exposed a stale-cart race after a profile change. Codex changed the form to wait for the updated cart and added a delayed-response browser assertion. These checks use a disposable database and simulated orders.

OpenAI Codex implemented the opt-in alternative search, expanded the browser and agent tests, reran the supplied intents, and kept the failed Pune approval criterion. Codex also created the release packaging, CPU inference adapter and CI check, configured the two Vercel deployments, pushed to the requested GitHub repository, checked fresh clones and prepared this documentation. Commits identify the assistant. The portal form and personal declarations remain with the applicant.

Local evidence uses Ollama Qwen3 0.6B. The hosted API is configured for [LiquidAI LFM2.5 350M](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF) with llama.cpp because the hosted gateway required card verification. No payment method was added. The production browser run exercised the CPU planner, recommendations, cart, approval, simulated placement, tracking and cancellation. Provider tests and the project scorer are separate from any AccioJob assessment.

## Phase 3

OpenAI Codex examined source, the archive, the running PostgreSQL and HTTP services, tool responses and browser captures. It authored the black-box clients, offline scorer, release tests, guardrail changes, query improvements, proxy changes, CI, proposed hosting configuration and documentation. It initialized local Git and used current timestamps and a Codex identity. The initial commit captures the existing tree. It does not reconstruct historical authorship.

Codex used the official Python SDK to exercise the service, ran the local Qwen3 0.6B provider through Ollama, and checked package behavior against [MCP documentation](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x) and the [Ollama chat API](https://docs.ollama.com/api/chat). Discovery uses temperature zero and disables thinking on Ollama. Provider counts are recorded as returned. No paid-model billing estimate is supplied.

Decisions included treating missing profile budgets as ₹500 for ranking in the evaluator, keeping explicit temporary maxima monotone during MCP edits, and scoring the unavailable high-value example conservatively. See [evaluation](EVALUATION.md) and the [audit](docs/AUDIT.md). This is same-assistant verification. There has been no independent human certification, external scorer result or claim about the developer's personal authorship. Review the evidence before submitting.

## Phase 2

Codex resumed the interrupted verification on 26 December 2026. It inspected the saved layouts and reran the browser journeys, added delivered-order ranking, conversation-scoped status events and Romanized Hindi parsing, and expanded regression tests. Discovery proposals come from the local model. Monetary and safety rules, approvals, and user-visible summaries are implemented in application code.

Codex implemented the MCP client, state machine, model adapters, streaming, Next.js application and verification suites. It ran Ollama locally, inspected Chromium screenshots and used browser failures to fix synchronization. The selected runtime model is Qwen3 0.6B via Ollama. The original Phase 1 statement below describes that earlier implementation only.

## Phase 1

OpenAI Codex read the challenge and official dataset, examined local tools, checked the MCP Python SDK implementation and official transport examples, wrote the application, SQL, browser checkout, tests, container configuration, workflow and documentation, and ran verification commands on this workstation. It used the official archive to derive field mappings and test inputs. The catalogued restaurant and dish data comes from that archive. No external LLM is called by the runtime service. No Git commits or human reviews are claimed.

