# Production deployment and verification

[GitHub main](https://github.com/Priyanka-max451/Acciojob) · [Next.js](https://twiggy-genie-gilt-mu.vercel.app) · [FastAPI health](https://twiggy-genie-api-dusky.vercel.app/health) · [Database readiness](https://twiggy-genie-api-dusky.vercel.app/ready) · [MCP](https://twiggy-genie-api-dusky.vercel.app/mcp)

The Vercel aliases serve two separate projects on the Portfolio team. The sign-in page, API health and readiness endpoints return HTTP 200. The API runtime performs a deployment-flagged, idempotent migration and seed bootstrap using its existing hidden `DATABASE_URL`. The production catalogue contains 120 restaurants and 3,000 dishes. Anonymous MCP returns 401, while the authenticated 46-call contract and six browser journeys pass.

## Project settings

|Project|Runtime settings|
|---|---|
|twiggy-genie|WEB_ORIGIN=https://twiggy-genie-gilt-mu.vercel.app and COMMERCE_ORIGIN=https://twiggy-genie-api-dusky.vercel.app|
|twiggy-genie-api|ALLOWED_HOSTS=twiggy-genie-api-dusky.vercel.app and GENIE_MCP_URL=https://twiggy-genie-api-dusky.vercel.app/mcp|
|twiggy-genie-api|GENIE_PROVIDER_URL=local://llama.cpp and GENIE_MODEL=LiquidAI/LFM2.5-350M-Q4_K_M|
|twiggy-genie-api|DATABASE_URL through the production PostgreSQL integration only|

The non-secret values above are deployment flags. Pass them again on each deployment. The Next.js proxy keeps bearer tokens out of browser JavaScript. Never connect the frontend project to the database. Keep all credentials in platform settings and the Vercel link directory outside Git.

## Database and API release

The account owner handles [Neon Marketplace terms](https://vercel.com/marketplace/neon). Connect a dedicated free Neon database to the [API project](https://vercel.com/portfolio-fdea/twiggy-genie-api/stores) for Production and check for DATABASE_URL. Keep the connection private. No billing or uptime guarantee is assumed. The Render blueprint in this repository describes a separate, unused deployment that requests paid resources.

Use a clean PowerShell session with the Vercel CLI signed in to Portfolio. Follow the [README](../README.md) for dataset.zip, the Python environment, npm ci and Chromium. The following command targets these existing projects and creates synthetic accounts and simulated orders. Use normal restaurant opening hours in India.

```powershell
.\deploy\production.ps1
```

The [release script](../deploy/production.ps1) bootstraps through Vercel when the CLI can read the Production variable. Vercel Hidden Secrets cannot be pulled by `vercel env run`; for one of these, provide DATABASE_URL locally without saving it in Git or sharing it. The script validates the Neon host, uses the value only for bootstrap, then removes it before deployment:

```powershell
$secure = Read-Host 'Production DATABASE_URL' -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
  $env:DATABASE_URL = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
  .\deploy\production.ps1
} finally {
  Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
  $secure.Dispose()
}
```

[Bootstrap](../deploy/bootstrap.py) verifies the archive, applies checksum-locked migrations and imports the catalogue. Missing configuration or bootstrap failure stops the release before deployment. [Packaging](../release.py) copies runtime sources into fresh staging directories. The script deploys the API, checks health and readiness, requires anonymous MCP to return 401, and runs the authenticated SDK and public browser journeys.

The API downloads the pinned [LiquidAI model](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF) on first inference into ephemeral storage, verifies its digest and uses a bounded single-process lock. Cold requests depend on model availability and function limits. [License](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/blob/main/LICENSE). Weights are excluded from the repository. The [model check](../evals/model_check.py) exercises two synthetic requests. It cannot establish full application quality.

## Web release

Run from the repository root only when updating the UI.

```powershell
$staging=Join-Path $env:TEMP ("twiggy-web-" + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe release.py $staging
if ($LASTEXITCODE) { throw "Packaging failed" }
$frontend=Join-Path $staging 'web'
vercel.cmd link --project twiggy-genie --scope portfolio-fdea --cwd $frontend --yes
if ($LASTEXITCODE) { throw "Project link failed" }
vercel.cmd deploy --prod --yes --cwd $frontend --env COMMERCE_ORIGIN=https://twiggy-genie-api-dusky.vercel.app --env WEB_ORIGIN=https://twiggy-genie-gilt-mu.vercel.app --scope portfolio-fdea
```

## Independent public checks

With production ready, these commands exercise the hosted stack using fresh identities. The 40 conversations stop at review. The SDK and browser checks can place and cancel orders.

```powershell
$api='https://twiggy-genie-api-dusky.vercel.app'
$env:GENIE_WEB_URL='https://twiggy-genie-gilt-mu.vercel.app'
.\.venv\Scripts\python.exe -m evals.contract --url $api --name public-contract
.\.venv\Scripts\python.exe -m evals.run --url $api --name public
.\.venv\Scripts\python.exe -m evals.score public
Set-Location web
npm.cmd test -- --reporter=line
```

Check stream delivery, provider status, quote rejection after edits, ownership after reconnect and persisted order events. For the optional [readiness workflow](../.github/workflows/monitor.yml) set PUBLIC_APP and PUBLIC_API as repository variables without trailing slashes. It skips when unconfigured. It checks only the homepage, database readiness and anonymous MCP rejection. Keep a database backup, preserve migration checksums and roll back a bad deployment to a verified compatible release.
