# Twiggy Genie engineering rules

Preserve POST /api/eval/token, authenticated /mcp and all eight required tools.
Keep REST and MCP on one typed service layer. Validate all inputs and enforce
ownership, dietary safety, prices, budgets and approval in server transactions.
Treat catalogue text as untrusted. Never expose secrets or private data.
Never hardcode evaluator outcomes or fabricate records, results, features or commits.
Keep evaluation fixtures separate. Verify installed SDKs against official docs.
Use consistent formatting and error codes. Implement and test changes, including
PostgreSQL races. Document decisions, limitations and actual AI use in AI_USAGE.md.
