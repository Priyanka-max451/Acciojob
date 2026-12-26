# Run from a checkout with the official archive, Python venv and Vercel CLI.
# This targets only the existing production API. It never installs integrations.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
$api = 'https://twiggy-genie-api-dusky.vercel.app'
$team = 'portfolio-fdea'
$project = 'twiggy-genie-api'
if ($env:DATABASE_URL) { throw 'Use a clean shell without a local DATABASE_URL.' }
& $python seed.py --audit
if ($LASTEXITCODE) { throw 'Dataset audit failed.' }
vercel.cmd env run --scope $team -p $project -e production -- $python -m deploy.bootstrap
if ($LASTEXITCODE) { throw 'Production database unavailable or initialization failed. Deployment stopped.' }
$staging = Join-Path $env:TEMP ("twiggy-release-" + [guid]::NewGuid().ToString('N'))
& $python release.py $staging
if ($LASTEXITCODE) { throw 'Packaging failed.' }
$backend = Join-Path $staging 'api'
vercel.cmd link --yes --project $project --scope $team --cwd $backend
if ($LASTEXITCODE) { throw 'API project link failed.' }
vercel.cmd deploy --prod --yes --cwd $backend --scope $team `
    --env GENIE_PROVIDER_URL=local://llama.cpp `
    --env GENIE_MODEL=LiquidAI/LFM2.5-350M-Q4_K_M `
    --env ALLOWED_HOSTS=twiggy-genie-api-dusky.vercel.app `
    --env GENIE_MCP_URL=$api/mcp
if ($LASTEXITCODE) { throw 'API deployment failed.' }
foreach ($path in 'health','ready') {
    if ((Invoke-RestMethod "$api/$path" -TimeoutSec 60).ok -ne $true) { throw "$path failed" }
}
$code = curl.exe --max-time 60 -sS -o NUL -w '%{http_code}' -H 'Content-Type: application/json' -d '{}' "$api/mcp"
if ($code -ne '401') { throw 'Expected authenticated MCP boundary.' }
& $python -m evals.contract --url $api --name public-contract
if ($LASTEXITCODE) { throw 'Public SDK checks failed.' }
$env:GENIE_WEB_URL = 'https://twiggy-genie-gilt-mu.vercel.app'
Set-Location web
npm.cmd test -- --reporter=line
if ($LASTEXITCODE) { throw 'Public browser checks failed.' }
