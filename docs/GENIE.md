# Genie assistant

## Local setup

Use Docker Desktop with Linux containers, Node 22.24 and Ollama. The [Ollama tool API](https://docs.ollama.com/capabilities/tool-calling) runs locally without a cloud key. The small [Qwen3 model](https://ollama.com/library/qwen3:0.6b) fits this workstation. Verify `ollama show qwen3:0.6b` lists tools. Follow README.md to download dataset.zip and set COMPOSE_ENV_FILES to the external password file first.

```powershell
ollama pull qwen3:0.6b
docker compose up -d --build
curl.exe -fsS http://127.0.0.1:8000/ready
Set-Location web
npm.cmd ci
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1
```

Open [Twiggy Genie](http://127.0.0.1:3000). Create a registered account. The public evaluation endpoint stays separate. Use a city-centre estimate or supply address coordinates. In Explore, click the restaurant name on a result to browse its menu. Use the cart review to start a new approval after changing preferences.

For development use `npm run dev`. For a native API set GENIE_PROVIDER_URL to http://127.0.0.1:11434/api/chat and GENIE_MODEL to the installed tag. Compose defaults to http://host.docker.internal:11434/api/chat. Linux users may need host gateway configuration. Do not expose Ollama publicly. Setting GENIE_MODEL to an empty string disables model calls. A trusted OpenAI-compatible Chat Completions endpoint can be specified using its full HTTPS URL, supported model ID and GENIE_API_KEY. The optional hosted path sends discovery messages to that provider. It has not been exercised with cloud credentials.

The [Vercel configuration](DEPLOYMENT.md) uses a local CPU model inside the API function. The local Compose test results below use Ollama.

## How a turn works

The Next.js server keeps the bearer in an HTTP-only SameSite cookie and forwards it to allowlisted same-origin API routes. The browser never receives the upstream login response. COMMERCE_ORIGIN defaults to the loopback API. The API defaults GENIE_MCP_URL to its own /mcp endpoint over HTTP. Use TLS and a trusted fixed address for separate deployments.

POST /api/threads creates an owned conversation. GET lists recent threads. GET /api/threads/{id} retrieves its last 100 messages with the revision and busy state. POST to that URL with message, revision and optionally cart_version starts an SSE response. The server claims the revision with a row lock and an expiring lease. One accepted turn runs to completion even when the listener disconnects. The browser aborts the stream and reloads the durable snapshot. Refresh reconnects by polling while busy. Revision plus event sequence identifies duplicates. There is no replay of a checkout on reconnect. A stale lease leads to order history reconciliation on the next turn.

The planner receives a projected read-only search schema discovered at runtime. It proposes cuisine, restaurant and dish names. Server code accepts only literal evidence, parses numeric and safety constraints separately, resolves references and chooses permitted mutations. The model has no approval tool, catalogue prose, password or checkout identifier in its input. Structured response templates and React components render price, food and order information directly from results. When a provider fails or is unconfigured, the UI reports a keyword fallback. Failure to match strict constraints never triggers automatic relaxation.

Each turn discovers tools and validates the outgoing schema and returned envelope using the official client. Calls are bounded to ten with no repeated identical request in a turn. Connection setup and discovery can retry once before any action. Tool invocations have a 30-second timeout within an 85-second turn deadline. There are no automatic mutation retries. The approval gate stores the preview token only in server state. An explicit affirmative turn consumes the pending state. Over ₹2,000 the next step asks for password re-entry through the existing registered HTTP approval endpoint before the MCP placement. Passwords are passed separately from message content. Normal ordering never requires the model to recognize approval.

### Stream events

|Event|Payload|
|---|---|
|message_start, complete|Turn revision, final phase on completion|
|tool_start, tool_result|Actual tool name, allowlisted inputs, result code, selected totals/counts, elapsed milliseconds|
|provider|Model, provider, status and available token/time counts|
|text_delta|A complete text fragment produced during the turn|
|recommendations|Validated search rows and suggested quantity|
|cart_updated, preview, high_value_required|Authoritative cart, with no raw confirmation ID|
|confirmation_required, order_placed|Approval transition or successful order reference|
|status_changed|Order snapshot returned by a tracking or cancellation call|
|error|Recoverable code|

The Orders view polls every ten seconds. The latest active chat tracking card opens GET /api/threads/{id}/status/{order_id} as an EventSource. The server verifies both thread ownership and a previously returned order in that thread. It checks track_order over MCP every ten seconds and pushes changes via SSE. The event ID combines order ID and lifecycle state. Reconnection sends the last event ID to suppress duplicate transitions. Closing a card stops its subscription. Earlier cards remain historical snapshots. PostgreSQL schedules the simulated transitions, so reconnecting after a restart can recover the current status.

## Recommendations and language

Ask “Recommend South Indian food” or “Suggest something spicy”. Genie looks at up to 40 recent orders through MCP and counts dishes in delivered orders. It moves familiar dishes up within the first 20 eligible results and explains why. It never changes a price, dietary constraint, allergy, or delivery limit to make a previous choice fit.

Romanized Hindi modifiers can be mixed with English. Try “300 ke andar kuch teekha veg, bina peanut ke” or “500 rupaye ke andar, 30 min mein”. After choosing a dish, try “do kar do”, “bas ek kar do” or “thoda kam spicy chahiye”. “Mera order kahan hai?” checks status. “Order cancel karo” requests cancellation of a single active order. Responses are in English. Placement consent uses the original user input or the confirmation button. Translation never grants consent.

If a requested dish is unavailable, a second search may find related dishes within the same limits. Check the distinct suggestion and select it explicitly. A bare “yes” cannot add an alternative. [Example in Pune](screens/alternative.png).

## Verification

From the project root run `docker compose exec -T api python -m pytest -q -p no:cacheprovider`. From web run `npm run check`, `npm run build`, `npx playwright install chromium --only-shell` and `npm test`. Browser journeys launch the production build at 127.0.0.1:3118, create real local accounts, and place simulated orders. Use a local test stack. The live browser suite uses Bengaluru during restaurant hours and a running tool-capable Ollama model. The API suite controls time in its isolated test schema.

## Assets

Photography is illustrative. Downloaded from Unsplash under the [Unsplash license](https://unsplash.com/license). Source images are [curries](https://images.unsplash.com/photo-1585937421612-70a008356fbe), [greens](https://images.unsplash.com/photo-1512621776951-a57141f2eefd), [snacks](https://images.unsplash.com/photo-1601050690597-df0568f70950), [noodles](https://images.unsplash.com/photo-1569718212165-3a8278d5f624) and [dessert](https://images.unsplash.com/photo-1551024506-0bccd828d307). Typeface packages include their respective licenses. The bowl and leaf mark is original SVG.

