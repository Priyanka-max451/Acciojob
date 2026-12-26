# AI assistance

## Phase 3

OpenAI Codex examined source, the archive, the running PostgreSQL and HTTP services, tool responses and browser captures. It authored the black-box clients, offline scorer, release tests, guardrail changes, query improvements, proxy changes, CI, proposed hosting configuration and documentation. It initialized local Git and used current timestamps and a Codex identity. The initial commit captures the existing tree. It does not reconstruct historical authorship.

Codex used the official Python SDK to exercise the service, ran the local Qwen3 0.6B provider through Ollama, and checked package behavior against [MCP documentation](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x) and the [Ollama chat API](https://docs.ollama.com/api/chat). Discovery uses temperature zero and disables thinking on Ollama. Provider counts are recorded as returned. No paid-model billing estimate is supplied.

Decisions included treating missing profile budgets as ₹500 for ranking in the evaluator, keeping explicit temporary maxima monotone during MCP edits, and scoring the unavailable high-value example conservatively. See [evaluation](EVALUATION.md) and the [audit](docs/AUDIT.md). This is same-assistant verification. There has been no independent human certification, external scorer result or claim about the developer's personal authorship. Review before publishing or submitting.

## Phase 2

Codex resumed the interrupted verification on 26 December 2026. It inspected the saved layouts and reran the browser journeys, added delivered-order ranking, conversation-scoped status events and Romanized Hindi parsing, and expanded regression tests. Discovery proposals come from the local model. Monetary and safety rules, approvals, and user-visible summaries are implemented in application code.

Codex implemented the MCP client, state machine, model adapters, streaming, Next.js application and verification suites. It ran Ollama locally, inspected Chromium screenshots and used browser failures to fix synchronization. The selected runtime model is Qwen3 0.6B via Ollama. The original Phase 1 statement below describes that earlier implementation only.

## Phase 1

OpenAI Codex read the challenge and official dataset, examined local tools, checked the MCP Python SDK implementation and official transport examples, wrote the application, SQL, browser checkout, tests, container configuration, workflow and documentation, and ran verification commands on this workstation. It used the official archive to derive field mappings and test inputs. The catalogued restaurant and dish data comes from that archive. No external LLM is called by the runtime service. No Git commits or human reviews are claimed.

