# Run from any directory. Services outlive this launcher.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$front = Join-Path $root 'frontend'
$logs = Join-Path $root '.local\startup-private'
$npm = (Get-Command npm.cmd -ErrorAction Stop).Source
foreach ($file in @($python,"$front\node_modules\.bin\react-scripts.cmd","$front\package.json")) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing dependency $file" }
}
function Test-DealSenseService([int]$Port) {
    try {
        if ($Port -eq 8000) {
            $health = Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 5
            $api = Invoke-RestMethod 'http://127.0.0.1:8000/openapi.json' -TimeoutSec 8
            return ((Invoke-WebRequest 'http://127.0.0.1:8000/docs' -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200 -and
                $health.status -eq 'ok' -and $health.audience_runtime -and
                $health.core_database -eq 'connected' -and $health.simulation_database -eq 'connected' -and
                $api.info.title -eq 'DealSense AI Backend' -and $null -ne $api.paths.'/api/enterprise/analytics')
        }
        $page = Invoke-WebRequest "http://localhost:$Port/" -UseBasicParsing -TimeoutSec 8
        if ($page.StatusCode -ne 200 -or !$page.Content.Contains('DealSense Community') -or
            !$page.Content.Contains('/static/js/bundle.js')) { return $false }
        # Both sites use the same HTML template. Verify CRA compiled the expected entry.
        $site = if ($Port -eq 3001) { 'dealsense' } else { 'social' }
        $client = New-Object Net.WebClient
        try {
            $bundle = $client.DownloadString("http://localhost:$Port/static/js/bundle.js")
            return $bundle.Contains(('const site = "{0}"' -f $site))
        } finally { $client.Dispose() }
    } catch { return $false }
}

Push-Location $root
try {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $env:DEALSENSE_DB_MODE = 'sqlite'
    $pair = "$($root.Replace('\','/'))/.local/audience-development/integration"
    $env:SIM_DATABASE_URL = "sqlite:///$pair/sim.sqlite"
    $env:DEALSENSE_DATABASE_URL = $env:CORE_DATABASE_URL = "sqlite:///$pair/core.sqlite"
    $env:DEALSENSE_AUDIENCE_DB = "$pair/sim.sqlite"
    $env:CORS_ORIGINS = 'http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001'
    $env:DEALSENSE_AUDIENCE_ORIGINS = $env:CORS_ORIGINS
    $env:DEALSENSE_AUDIENCE_HTTP = 'loopback'
    $env:HF_HUB_OFFLINE = $env:TRANSFORMERS_OFFLINE = '1'
    $env:BROWSER = 'none'
    $env:HOST = '127.0.0.1'
    & $python -c 'from backend.core.web_startup import validate_pair, PAIR; validate_pair(PAIR); print(PAIR)'
    if ($LASTEXITCODE) { throw 'Integration database validation failed.' }
    if (!(Test-Path -LiteralPath $logs)) {
        New-Item -ItemType Directory -Path $logs | Out-Null
        & icacls $logs /inheritance:r /grant:r "$([Security.Principal.WindowsIdentity]::GetCurrent().Name):(OI)(CI)F" | Out-Null
        if ($LASTEXITCODE) { throw 'Unable to restrict startup directory.' }
    }
    $acl = Get-Acl -LiteralPath $logs
    if (!$acl.AreAccessRulesProtected -or ($acl.Access | Where-Object { $_.IdentityReference.Value -ne [Security.Principal.WindowsIdentity]::GetCurrent().Name })) {
        throw "Check owner-only permissions on $logs"
    }
    & $python -c 'import os,secrets; from backend.core.web_startup import KEY,configure_web,preflight; configure_web(); os.getenv(''DEALSENSE_AUDIENCE_SECRET'') or KEY.exists() or KEY.open(''x'').write(secrets.token_urlsafe(48)); preflight()'
    if ($LASTEXITCODE) { throw 'Signing configuration failed.' }
    $listeners = @(Get-NetTCPConnection -State Listen,Bound | Select-Object -ExpandProperty LocalPort)
    $pending = @()
    foreach ($port in 8000,3001,3000) {
        if ($listeners -contains $port) {
            if (!(Test-DealSenseService $port)) { throw "Port $port is occupied by an unrelated or unready service. Nothing was stopped." }
            Write-Host "Reusing healthy service on $port"
        } else { $pending += $port }
    }
    foreach ($port in $pending) {
        $exe = $npm
        $dir = $front
        $arguments = 'run start:social'
        if ($port -eq 8000) {
            $exe = $python
            $dir = $root
            $arguments = '-m uvicorn backend.main:app --host 127.0.0.1 --port 8000'
        } elseif ($port -eq 3001) { $arguments = 'run start:dealsense' }
        $proc = Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $dir -WindowStyle Hidden -PassThru -RedirectStandardOutput "$logs\$port.out" -RedirectStandardError "$logs\$port.err"
        $deadline = (Get-Date).AddMinutes(4)
        while (!(Test-DealSenseService $port)) {
            if ($proc.HasExited -or (Get-Date) -gt $deadline) { throw "Service $port failed readiness. See $logs\$port.err and $logs\$port.out" }
            Start-Sleep -Seconds 2
        }
        Write-Host "Service $port ready"
    }
    foreach ($port in 8000,3001,3000) {
        if (!(Test-DealSenseService $port)) { throw "Service $port stopped responding." }
    }
    Write-Host 'Verified http://127.0.0.1:8000/docs http://localhost:3001/login http://localhost:3000/'
} finally { Pop-Location }
