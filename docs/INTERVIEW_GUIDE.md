# Technical walkthrough

Use [the release gate](../IMPLEMENTATION_STATUS.md) and [actual results](../evals/results/submission.md) alongside the code. Explain what you personally reviewed and identify the parts generated with Codex. Keep the distinction between local and hosted evidence clear.

## Five-minute demonstration

1. Start with /ready and a fresh evaluation identity. Run `python -m evals.contract`. Point out that the SDK negotiates the transport, discovers schemas, exercises every required operation and tries a second owner without loading React or calling Genie.
2. Register through the web app during Bengaluru opening hours. Ask for spicy vegetarian food within 30 minutes under ₹300 and no peanuts. Open the trace, explain the constraints and pick a result. Inspect its quantity, ETA, total and allergy warning before confirming. A different time of day may produce a safe no-match.
3. Try increasing the quantity beyond the limit. Inspect view_cart after rejection. Use the explicit temporary limit reset only if the user changes the budget. Cancel a preview and try “yes” again. Show how the absence of a pending quote prevents purchase.
4. In a clean Bengaluru vegetarian test cart, ask for “add D0001 x6” during opening hours. On the supplied catalogue this is ₹2,058. Show the separate password prompt, place a simulated order, refresh, track and cancel while still PLACED or ACCEPTED.
5. Open the two contract JSON artifacts and show the lost-limits failure and its correction. Explain why intent 5 cannot prove the extra approval step and show the independent browser and boundary tests.

## Questions to be ready for

**Why one application and MCP?** The REST UI and external agents need the same pricing and safety decisions. api.dispatch validates one contracts.py registry before commerce.execute. A modular monolith keeps the preview, immutable order lines, event creation and cart reset in a single PostgreSQL transaction. MCP provides standardized discovery and invocation across client languages. The agent pays an extra transport cost for testing the same path as an outside client.

**How does the handshake work?** gateway.open_session supplies an authenticated HTTP client to the SDK. It initializes, requests tools/list, validates request and result schemas and calls tools/call. api.lifespan runs a stateless StreamableHTTPSessionManager. JSON replies contain ok, code and data. Tool failures also set isError. Stateless HTTP does not mean stateless orders. PostgreSQL holds business state. Inspect test_transport.test_protocol and evals/contract.py.

**Can the language model authorize payment?** No payments exist. provider.ChatPlanner can suggest three discovery fields. language.merge_proposal requires evidence in the utterance. agent.respond interprets literal restrictions, handles ambiguous references, stores a pending quote and accepts a narrow affirmative only for a current preview. The password is sent separately for registered high-value approval. An external client with a bearer is responsible for asking the human. A token proves possession.

**What happens if two clients confirm?** commerce.checkout locks the cart and then the owned confirmation. It checks expiry, version, fresh item details, approval and the persisted snapshot. An expiry-guarded update, unique order digest and transaction prevent duplicate creation. A stale profile, address or cart version invalidates the review. Demonstrate test_core.test_race and test_release.test_concurrent_edits. If the response is lost, reconcile through order_history before making any new purchase.

**Where are allergies and budgets enforced?** safety.safe intersects profile and temporary diets and normalizes aliases. Unknown allergy metadata blocks allergy-sensitive selections. safety.strengthen accumulates allergens and tightens limits. check_budget uses Decimal and complete quantities. Default profile budget affects ranking. An explicit cap persists even after clearing items. The separate account reset is deliberate. Profile restrictions remain. Neither an item label nor an injected description is a trusted instruction.

**How are recommendations grounded?** catalogue.search ranks only eligible rows. ETA uses preparation plus Haversine distance with a 1.25 detour factor and 25 km/h assumed speed. Missing addresses use the city mean. Shared delivery uses the slowest line. History reorders a bounded eligible page using delivered items. No nutrition field establishes whether a dish is light. Availability uses Asia/Kolkata and restaurant hours including overnight intervals.

**How do sessions and streaming work?** accounts.identity resolves the digest on the current transaction. Every lookup is scoped to its owner. conversation.begin uses a revision and lease. chat streams SSE tool events, recommendations, previews and grounded text. save stores the accepted turn. order_feed rechecks thread ownership and reads MCP status every ten seconds. commerce.track exposes only elapsed database events. Restarting the worker keeps the original schedule. See test_agent.test_live_subscription_and_delivery_memory and test_core.test_process_restart_and_immutable_price.

**How do you know the fixes worked?** evals/run.py uses fresh users. evals/score.py recomputes eligibility from the archive and verifies persisted effects. Before the fix a valid revise_cart call with empty limits removed soy and budget constraints. Now it merges limits under the cart lock. The direct suite observes both preservation and rejection. Six missed searches also recovered after filtering preference words. Show the disconnected task under load as well as the final run.

**What would you change at scale?** Measure latency by provider, database, tool and browser. Keep transaction boundaries short. Scale bounded pools with available database connections. Apply shared ingress limits, retention policies, monitored backups and separate migration credentials. Batch live status polling if measurements justify it. Avoid caching authorization, carts, quotes or allergy-filtered results across users. Validate cloud model quality separately and instrument fallbacks.
