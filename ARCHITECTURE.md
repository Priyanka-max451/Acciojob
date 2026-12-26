# Architecture decisions

```mermaid
flowchart LR
  B[Browser] -->|HttpOnly cookie| N[Next.js]
  N -->|REST and SSE| A[FastAPI]
  E[External client] -->|POST /api/eval/token| A
  E -->|Bearer Streamable HTTP| M[MCP at /mcp]
  A --> C[Conversations and agent]
  C -->|Discovery only| L[Ollama or CPU planner]
  C -->|Official SDK| M
  M --> S[Commerce service]
  A --> S
  S --> P[(PostgreSQL)]
  A --> P
  C --> P
```

Local Compose runs the API and database. The host runs Next and Ollama. [Vercel](docs/DEPLOYMENT.md) separates Next.js and FastAPI. The agent connects to the canonical HTTPS MCP endpoint. The CPU planner constrains JSON using a grammar derived from the search schema. Managed PostgreSQL is required for readiness.

## Relationships and trust boundaries

```mermaid
erDiagram
  USERS ||--o{ SESSIONS : owns
  USERS ||--|| PROFILES : configures
  USERS ||--o{ USER_ALLERGENS : excludes
  USERS ||--o| ADDRESSES : locates
  USERS ||--|| CARTS : owns
  CARTS ||--o{ CART_ITEMS : contains
  RESTAURANTS ||--|{ DISHES : serves
  DISHES ||--o{ DISH_ALLERGENS : declares
  DISHES ||--o{ CART_ITEMS : selected
  USERS ||--o{ CONFIRMATIONS : previews
  CONFIRMATIONS ||--o| ORDERS : authorizes
  ORDERS ||--|{ ORDER_ITEMS : freezes
  ORDERS ||--|{ ORDER_EVENTS : schedules
  USERS ||--o{ CONVERSATIONS : owns
  CONVERSATIONS ||--o{ MESSAGES : persists
```

Registered passwords use Argon2. A random 256-bit bearer token has a 24-hour lifetime. The browser proxy sets a SameSite Strict cookie and hides the token from client scripts. The backend checks its digest and expiry in the database and derives ownership from the session. Each evaluation profile has an independent passwordless account.

Tampered prices, replay, guessed IDs and catalogue instructions meet separate controls. Strict schemas reject extra fields. Transactions recalculate total and verify owner and preview. Restaurant descriptions stay out of model inputs. A compromised bearer, a privileged database operator or an external approval client that fails to collect consent remain trust risks. See [security](SECURITY.md).

## Single process, two transports

FastAPI owns the lifespan of the official MCP SDK manager. The ASGI route receives requests at /mcp directly. Both transports use contracts.py and call commerce.execute, with accounts.py managing user sessions. Blocking database work runs in worker threads. The operation registry generates REST routes and MCP discovery. Tool responses share a typed envelope with operation-specific dictionaries. Input validation rejects unexpected fields. The server uses no conversational instructions to authorize actions.

SQLAlchemy sessions own short PostgreSQL transactions. Parameterized statements make locks and projections explicit. The initial schema and integrity migration are numbered in migrate.py and protected by a checksum ledger and transaction advisory lock. This project uses forward SQL migrations instead of ORM entity mappings and Alembic autogeneration. Append migrations without modifying applied files. seed.py checks the official file representations and uses psycopg batch inserts on the SQLAlchemy connection.

## Discovery

Use a single city per account and one active address. A city change clears that address. With no address, average all 20 restaurant coordinate pairs in the city and mark results estimated_location. A supplied coordinate pair is trusted as a location preference. There are no city boundary polygons to validate it against.

Haversine distance uses radius 6,371 km. Multiply by 1.25 for indirect roads and divide by 25 km/h, rounding travel minutes up. Add prep_minutes. Simultaneous preparation and shared delivery give the maximum line ETA for a single restaurant. Quantity does not multiply preparation time. No mandatory fees are supplied, so fees are zero.

At most 500 dishes in a city are scanned. Hard filters precede deterministic scoring. Add restaurant and dish ratings, add 2 for preferred cuisine, subtract ETA/40, price/500, half the absolute distance from preferred spice and 1 for exceeding the default budget. Break ties by dish ID. Pagination follows ranking. Restaurant names and titles are display data. Only the structured tags drive diet and allergy checks.

If an exact multiword dish search is empty, Genie can make an additional search for a related ingredient while retaining the active restrictions. The result is labeled as a different dish. Approval of a prior cart or a bare affirmative cannot select it.

## Cart and checkout

A user has one cart with a stable owner key. PostgreSQL locks that row before reading current preferences and editing the cart. Replacement edits require the current version and validate the complete candidate before any writes. Clearing keeps active limits. A successful purchase resets the cart and active limits. Diet restrictions intersect and allergies accumulate. Hard ceilings can be deliberately replaced via the account API. A profile change can leave an invalid cart. view_cart reports problems so the user can remove items.

Preview stores the digest of a random 256-bit token plus a five-minute expiry, owner, version and full calculated snapshot. Address or profile changes increment the version. Placement locks the cart and confirmation, reads current dish and restaurant rows under shared locks, revalidates the order, compares the snapshot and checks extra approval. An expiry-guarded update consumes the quote in the same transaction as order creation, event scheduling and cart reset. Unique order confirmation references and composite ownership constraints provide additional protection. Database triggers freeze purchased totals and line prices. Monetary arithmetic uses PostgreSQL numeric and Python Decimal until JSON presentation.

The lifecycle simulator stores scheduled UTC instants at placement. ACCEPTED occurs after one minute and PREPARING after three. OUT_FOR_DELIVERY begins five minutes before ETA with a four-minute minimum since placement. DELIVERED occurs at ETA. The official minimum prep time is ten minutes. Tracking includes only due events. Cancellation locks the owned order, permits PLACED or ACCEPTED, removes future events and records CANCELLED. Restarting requires no in-memory recovery or worker.

## Genie application

The Next.js server proxies authenticated browser calls through an HTTP-only session cookie. The FastAPI conversation router persists owned turns and revision leases separately from the commerce service. The assistant uses the official MCP client over Streamable HTTP. A bounded state machine accepts evidence from a read-only model proposal and literal constraints from language.py. It renders results from tool data. The agent cannot use an LLM response as approval.

The revise_cart tool replaces lines and tightens temporary limits under a version check. A spice swap uses replace_spice. Other active restrictions remain in effect. Registered accounts use the separate password endpoint. The /approve page remains available.

```mermaid
stateDiagram-v2
  [*] --> Intent
  Intent --> Clarify: missing reference
  Clarify --> Intent
  Intent --> Discover: bounded search
  Discover --> Edit: choose
  Edit --> Review: validated preview
  Review --> Edit: change or decline
  Review --> ExtraApproval: explicit yes above INR 2000
  ExtraApproval --> Placed: separate approval
  Review --> Placed: explicit yes within threshold
  Placed --> Tracking
  Tracking --> Cancelled: still eligible
  Review --> Recovery: expired or changed
  Recovery --> Intent
```

Each POST starts a revision-checked turn under a lease. The server streams numbered SSE events including tool results, model status, grounded text and UI updates. It persists the assistant response before the complete event. The browser can detach while a turn finishes. An interrupted turn reconciles history. The separate order stream uses Last-Event-ID, emits transitions or heartbeats and ends on cancellation or delivery.

```mermaid
sequenceDiagram
  participant U as User
  participant G as Genie
  participant M as API and MCP
  participant P as PostgreSQL
  G->>M: preview_order
  M->>P: Lock cart, validate and save quote digest
  M-->>G: Snapshot and private confirmation ID
  G-->>U: Exact total and consent prompt
  U->>G: Confirm
  opt Registered order above INR 2000
    G-->>U: Extra approval prompt
    U->>G: Password and approval for this quote
    G->>M: POST /api/approve
    M->>P: Verify and record separate approval
  end
  G->>M: place_order with bound ID
  M->>P: Recheck, consume once, insert order and events, reset cart
  M-->>G: Committed result
```

History uses a bounded page and two batched child queries. Per-owner locking simplifies consistency at the cost of contention. SQLAlchemy checks connections on checkout. Size replica pools within PostgreSQL connection limits. Avoid caching personalized results. Public catalogue caching would require invalidation on price, availability and hour changes.

