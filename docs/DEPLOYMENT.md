# Publishing and verification

The local Compose application binds to loopback. This repository has no verified public endpoints yet. Keep the release gate closed until the checks below succeed. The intended operating window ends on 31 January, assumed to be 2027. Verify the year, exact challenge unlock and account eligibility in the organizer portal before publication.

## Repository

Use an account eligible for the challenge. The GitHub connector here can read repositories but cannot create one. Local Git and the connector identify different accounts. Check the active account explicitly. The following commands require the GitHub CLI. If missing on Windows install it with `winget install --id GitHub.cli -e` and reopen PowerShell.

```powershell
gh auth login --web --git-protocol https
gh api user --jq .login
git status --short
git log --oneline
gh repo create twiggy-genie --public --source=. --remote=origin --push
gh repo view --json url,createdAt,visibility
gh run list
```

Check creation time against the challenge unlock in UTC. Keep the real creation time and commit history. Review the public files, AI disclosure, image credits and competition rules personally. Inspect Actions results and protect main before accepting contributions.

## Hosting

Import [render.yaml](../render.yaml) using New Blueprint in a connected Render workspace. The file requests two paid web services and private PostgreSQL 17 in Singapore. Verify regional availability, CPU, memory, disk, backups, egress, spending limits and the dashboard total before authorizing the first sync. [Render compute plans](https://render.com/docs/compute-plans) and [pricing](https://render.com/pricing) describe billable resources. [Free services](https://render.com/docs/free) sleep after 15 idle minutes and free databases expire in 30 days. They are unsuitable for this operating window. No billing or quota has been verified.

* At initial sync supply GENIE_PROVIDER_URL with an HTTPS Chat Completions endpoint supporting function calling, GENIE_MODEL with the exact provider model ID and GENIE_API_KEY through the secret UI. Test with synthetic data before inviting users. The model receives the request text. Confirm retention settings, request limits and remaining credit through January. The local Ollama instance is unavailable from a public container.
* The [Docker build](https://render.com/docs/docker) receives FETCH_DATASET and verifies the archive. Only this non-secret build argument is referenced. The API starts on 8000 after migration and seeding. The database URL is supplied by the platform. The API adds its assigned hostname to the allowlist. The agent uses loopback MCP. Verify /ready first.
* The Node service uses the API hostname via a [Blueprint service reference](https://render.com/docs/blueprint-spec). Verify both assigned HTTPS names. For a custom frontend domain set the exact WEB_ORIGIN in the start command. The proxy streams responses and scopes the browser cookie to the frontend. Keep the API and proxy on HTTPS. Check for buffering, rate limiting by shared proxy IP, cold starts, password hashing memory pressure and timeouts using live requests. The production model, networking and Blueprint sync remain unverified.
* Set Actions repository variables PUBLIC_APP and PUBLIC_API to the two HTTPS origins without trailing slash. Enable workflow schedules and failure notifications. Run Public readiness manually. It checks the frontend, database readiness and an unauthenticated MCP rejection every half hour when configured. This is a lightweight check. It cannot establish full uptime or model health.
* Retain a database backup. Roll back an unhealthy deployment to the last verified image and web release. Never edit applied migration files. Use a forward migration for incompatible changes. Limit administrative access and avoid logging request payloads.

## Public smoke gate

Use fresh disposable accounts and the assigned URLs, during real Bengaluru service hours. Run from a clean checkout with the dependencies from the README. Test accounts and simulated orders persist in this database.

```powershell
$api=gh variable get PUBLIC_API
$env:GENIE_WEB_URL=gh variable get PUBLIC_APP
if (!$api.StartsWith("https://") -or !$env:GENIE_WEB_URL.StartsWith("https://")) { throw "Missing public URLs" }
.\.venv\Scripts\python.exe -m evals.contract --url $api --name public-contract
.\.venv\Scripts\python.exe -m evals.run --url $api --name public
.\.venv\Scripts\python.exe -m evals.score public
Set-Location web
npm.cmd test -- --reporter=line
```

Playwright uses new contexts and skips the local server when GENIE_WEB_URL is set. Check registration, login, page restoration, choice, preview, actual model trace, separate high-value consent, tracking, cancellation, keyboard and error recovery. Inspect the browser network panel for incremental SSE and the next scheduled status transition. Check JavaScript assets and responses for private configuration. Repeat the SDK checks from an independent network. Restart the API between tracking calls and check the same order with its original owner. Record the real app URL, API URL plus /mcp, date, model, provider limits and results before submission. Never submit a localhost URL.
