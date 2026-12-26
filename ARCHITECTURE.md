# Architecture decisions

## Single process, two transports

FastAPI owns the lifespan of the official MCP SDK manager. The ASGI route receives requests at /mcp directly. Both transports use contracts.py and call commerce.execute, with accounts.py managing user sessions. Blocking database work runs in worker threads. The operation registry generates REST routes and MCP discovery. Tool responses share a typed envelope with operation-specific dictionaries. Input validation rejects unexpected fields. The server uses no conversational instructions to authorize actions.

SQLAlchemy sessions own short PostgreSQL transactions. Parameterized statements make locks and projections explicit. The initial schema and integrity migration are numbered in migrate.py and protected by a checksum ledger and transaction advisory lock. This project uses forward SQL migrations instead of ORM entity mappings and Alembic autogeneration. Append migrations without modifying applied files. seed.py checks the official file representations and uses psycopg batch inserts on the SQLAlchemy connection.

## Discovery

Use a single city per account and one active address. A city change clears that address. With no address, average all 20 restaurant coordinate pairs in the city and mark results estimated_location. A supplied coordinate pair is trusted as a location preference. There are no city boundary polygons to validate it against.

Haversine distance uses radius 6,371 km. Multiply by 1.25 for indirect roads and divide by 25 km/h, rounding travel minutes up. Add prep_minutes. Simultaneous preparation and shared delivery give the maximum line ETA for a single restaurant. Quantity does not multiply preparation time. No mandatory fees are supplied, so fees are zero.

At most 500 dishes in a city are scanned. Hard filters precede deterministic scoring. Add restaurant and dish ratings, add 2 for preferred cuisine, subtract ETA/40, price/500, half the absolute distance from preferred spice and 1 for exceeding the default budget. Break ties by dish ID. Pagination follows ranking. Restaurant names and titles are display data. Only the structured tags drive diet and allergy checks.

## Cart and checkout

A user has one cart with a stable owner key. PostgreSQL locks that row before reading current preferences and editing the cart. Replacement edits require the current version and validate the complete candidate before any writes. Clearing keeps active limits. A successful purchase resets the cart and active limits. Diet restrictions intersect and allergies accumulate. Hard ceilings can be deliberately replaced via the account API. A profile change can leave an invalid cart. view_cart reports problems so the user can remove items.

Preview stores the digest of a random 256-bit token plus a five-minute expiry, owner, version and full calculated snapshot. Address or profile changes increment the version. Placement locks the cart and confirmation, reads current dish and restaurant rows under shared locks, revalidates the order, compares the snapshot and checks extra approval. An expiry-guarded update consumes the quote in the same transaction as order creation, event scheduling and cart reset. Unique order confirmation references and composite ownership constraints provide additional protection. Database triggers freeze purchased totals and line prices. Monetary arithmetic uses PostgreSQL numeric and Python Decimal until JSON presentation.

The lifecycle simulator stores scheduled UTC instants at placement. ACCEPTED occurs after one minute and PREPARING after three. OUT_FOR_DELIVERY begins five minutes before ETA with a four-minute minimum since placement. DELIVERED occurs at ETA. The official minimum prep time is ten minutes. Tracking includes only due events. Cancellation locks the owned order, permits PLACED or ACCEPTED, removes future events and records CANCELLED. Restarting requires no in-memory recovery or worker.

## Genie application

The Next.js server proxies authenticated browser calls through an HTTP-only session cookie. The FastAPI conversation router persists owned turns and revision leases separately from the commerce service. The assistant uses the official MCP client over Streamable HTTP. A bounded state machine accepts evidence from a read-only model proposal and literal constraints from language.py. It renders results from tool data. The agent cannot use an LLM response as approval.

The revise_cart tool atomically replaces lines and temporary limits under a version check. A swap can search a different spice range without mutating the current cart. Other active restrictions still apply. The separate registered password step uses the original approval endpoint. See [Genie design and setup](docs/GENIE.md) for lifecycle and failure semantics. The legacy /approve page remains available.

