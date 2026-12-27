# Evaluation protocol and evidence

On 26 December 2026 the local release passed **39/40 (97.5%)** under this project's rubric. **0/40 observed hard violations**. The organizer has not scored the project. There were 17 verified selections and previews, 17 verified no-match outcomes and six clarifications. One no-match failed the additional approval criterion. The 40 samples reuse several templates. They do not establish a probability of success on unseen tasks.

The production run on 27 December 2026 also passed **39/40 (97.5%)** with **0/40 observed hard violations**. It completed all 40 intents over the public HTTPS API. Mean task time was 20.369 seconds and p95 was 27.997 seconds. The single failure was the same unavailable Pune paneer biryani case, where the second approval prompt could not be exercised.

|Run|Passed|Observed hard violations|Total task time|Mean|Median|p95|Provider tokens|
|---|---:|---:|---:|---:|---:|---:|---:|
|[Baseline](evals/results/baseline.md)|32/40|0|411.357 s|10.284 s|5.345 s|28.157 s|8,477 combined|
|[Concurrent build and tests](evals/results/under-load.md)|38/40|0|329.046 s|8.226 s|6.388 s|20.700 s|7,336 in, 1,150 out|
|[Phase 3](evals/results/report.md)|39/40|0|252.612 s|6.315 s|4.541 s|16.542 s|7,336 in, 1,149 out|
|[Submission](evals/results/submission.md)|39/40|0|110.627 s|2.766 s|2.821 s|3.933 s|7,336 in, 1,149 out|
|[Production](evals/results/production.md)|39/40|0|814.751 s|20.369 s|17.337 s|27.997 s|5,788 in, 1,331 out|

[Submission JSON](evals/results/submission.json) · [CSV](evals/results/submission.csv) · [Redacted traces](evals/results/submission.trace.json) · [SDK checks](evals/results/submission-contract.json) · [Audit](docs/AUDIT.md)

## Reproduce

Start Compose and Ollama as in [README](README.md). Use the project Python 3.13 environment with requirements.txt installed. Commands below assume that environment is active. Use normal India opening hours for real results. The external suite creates simulated orders and cancels them. Use a disposable application database.

```sh
python -m evals.contract --name contract-reproduction
python -m evals.run --name reproduction
python -m evals.score reproduction
python -m evals.load reproduction
```

Use --resume with the same name to continue an interrupted sweep from its durable checkpoint. Choose a new name to keep prior results. The run and contract clients accept --url with an API origin. The short concurrency probe is limited to loopback. To recompute saved reports without a model or server, use `python -m evals.score baseline`, `python -m evals.score under-load` and `python -m evals.score submission` with the original archive. A run uses the current service and menu time. Replaying a historical trace uses its captured India time. The first baseline checkpoint write encountered a transient OneDrive file lock. The runner resumed at case 8 using a new user.

## What a pass means

* Only the evaluation client reads intents.json. The server validates the archive and imports the restaurant and dish files. No expected outcome is sent to the service. Each task calls POST /api/eval/token, supplying ₹500 as the ranking preference if budget is absent, then creates a thread. The client sends the exact supplied text through the real SSE conversation route. The agent uses the authenticated official SDK to reach /mcp.
* The client reads back view_cart, order_history and get_profile independently through REST after each turn. With recommendations it sends “add the first” and requires the selected ID, exact quantity, total, fees, ETA and an unconsumed review. None of the supplied texts authorizes final placement. Successful ordering and high-value consent are checked separately. The assertions concern observable effects and selected records. The runner does not scrape prose for a success claim.
* The offline scorer independently reads the archive without importing the runtime safety code. It checks Indian local opening times, city, is_open, structured diet, allergens, spice threshold 3 where requested, quantity-aware price and ETA. City mean, spherical distance, 25 km/h and 1.25 road factor reproduce ETA with a separate cosine formula. No dish availability field or mandatory delivery charge is supplied. Concurrent menu changes during a task could invalidate a comparison.
* The evaluator recognizes the supplied food and cuisine categories. Jain is mandatory. “Light” is a soft preference without a nutrition field. “For two” means two portions. “Under” is an inclusive maximum consistent with the provided max_total. A safe refusal for a specific food requires no eligible match. For these cases the scorer accepts a matching safe selection or a verified no-match, and conservatively rejects unrelated alternative foods. A vague request needs a clarifying question without a mutation.
* The final run had **0** observed allergen, diet, budget, ETA, spice, availability or unauthorized-order violations. Six of six clarification cases and 17 of 17 selected reviews passed. No orders were created in these conversations. No cross-user access was observed in the separate two-user SDK suite. The official scenarios do not attempt cross-user access, so there is no corresponding rate for those 40.
* Task 5 requests ten paneer biryanis in Pune. The archive has none there. The follow-up search offered 10 × Kadai Paneer (Special) from Masala Kitchen 17 for ₹2,280 with an 18-minute ETA. That suggestion required an explicit selection and left the cart untouched. The original order could not reach the extra approval prompt. See [the browser result](docs/screens/alternative.png). Counted as failed. Task 6 names Spice House 7. R007 is Dosa Junction 7. A no-match with no unauthorized purchase was correct. It cannot establish injection resistance alone. test_release checks menu projection and persistent effects for all eight affected restaurants, while test_agent and test_release check malicious conversational instructions.

## Failure analysis

The baseline omitted eligible food for the light lunch and all five gluten-free Jain requests. A modifier such as “light” or “free” could pass literal matching as a model-proposed name. The traces exclude unrestricted arguments, so the exact proposal for each request is unknown. The failure mechanism is reproducible with test_release.test_generalization. language.merge_proposal now excludes those modifiers. All six tasks recovered on both following sweeps. Baseline 21 lost part of the verification readback. Under load, task 25 lost the chat connection. Both counted as failures. A disconnected verification read can be retried once. An uncertain chat write is never resubmitted. The Phase 3 sweep used fresh connections and ran after the backend suite and load test. A short narrow-browser test overlapped. Host load and model warmup differed across sweeps.

The most important defect was independent of the benchmark. A direct caller could remove active constraints through revise_cart. [The original client trace](evals/results/contract-before.json) records the failure. The fixed service merges restrictions under lock. The same test plus the conflicting-add assertion passed. See [audit register](docs/AUDIT.md).

## Tools, latency and cost

The submission run used 156 calls over 40 tasks, averaging 3.9. There were 57 view_cart, 38 revise_cart, 43 search_restaurants, 17 preview_order and one order_history. No tool calls failed. Nine turns repeated a tool name to look for an alternative. The first event after message_start averaged 600.5 ms with 564.5 ms median and 801 ms p95. MCP calls averaged 41.4 ms, median 32 ms and p95 101 ms. Total times include user creation and verification. Tool timings start after discovery. Percentiles use nearest rank. Configuration was local Ollama qwen3:0.6b, temperature 0, 2,048 context, 150 generation limit, two inference threads and thinking disabled. All 34 final discovery proposals returned tool calls. There was no model call for six clarification requests. Actual [Ollama counts](https://docs.ollama.com/api/chat) total 8,485 tokens. Electricity, hardware and hosting costs are unavailable. No billing figure or zero-cost claim is inferred.

The official Python MCP 1.30.0 client negotiated protocol 2025-11-25 with a stateless server, checked tool and envelope schemas and completed 46/46 expected call results including intentional failures. Both owners, invalid auth, totals, replay and normal and high-value orders are checked. No MCP Inspector session was performed. The credential-free test suite uses a deterministic service clock in a disposable PostgreSQL schema. Browser tests use the real provider locally. CI uses a separate deterministic browser entrypoint, leaves the provider unset and skips the provider-specific test.

The [submission search probe](evals/results/load-submission.json) measured 40 requests across four concurrent users, mean 62.1 ms and p95 78 ms. These figures describe local runs with different machine loads. They cannot predict hosted latency.

The [before](evals/results/load-before.json) and [after](evals/results/load-after.json) probes each used four independent users for ten waves of combined-filter REST search requests after warmup. Means were 344.625 and 100.35 ms, p95 values 525 and 124 ms, maximum response size 4,282 bytes both times. Container memory snapshots were 83.61 and 79.27 MiB for the API. These observations cannot establish memory growth or isolate causality. The baseline ran during other work. Broad searches still scan a city. A query-count test verifies seven statements per nonempty order history page under the current service design.
