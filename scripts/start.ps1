$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Root "logs"
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$BackendPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Test-PortListening {
    param([int]$Port)
    try {
        $null = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop
        return $true
    }
    catch {
        return $false
    }
}

if (Test-PortListening 8000) {
    Write-Output "Backend already running on port 8000"
}
else {
    $backendLog = Join-Path $LogDir "backend.log"
    $backendPid = Join-Path $LogDir "backend.pid"
    $backendPythonCommand = if (Test-Path $BackendPython) { "& '$BackendPython'" } else { "python" }
    $backendCommand = "Set-Location '$BackendDir'; `$env:KMP_DUPLICATE_LIB_OK='TRUE'; `$env:PYTHONPATH='$BackendDir'; `$env:HF_ENDPOINT='https://hf-mirror.com'; ${backendPythonCommand} -m uvicorn app.main:app --host 0.0.0.0 --port 8000 *> '$backendLog'"
    $backendProcess = Start-Process -FilePath "powershell" -ArgumentList "-NoProfile", "-Command", $backendCommand -PassThru -WindowStyle Hidden
    Set-Content -Path $backendPid -Value $backendProcess.Id
    Write-Output "Backend started on http://127.0.0.1:8000"
}

if (Test-PortListening 3000) {
    Write-Output "Frontend already running on port 3000"
}
else {
    $frontendLog = Join-Path $LogDir "frontend.log"
    $frontendPid = Join-Path $LogDir "frontend.pid"
    $frontendCommand = "Set-Location '$FrontendDir'; Remove-Item Env:NEXT_PUBLIC_API_BASE -ErrorAction SilentlyContinue; `$env:NEXT_SERVER_API_BASE='http://127.0.0.1:8000'; `$env:NEXT_PUBLIC_APP_URL='http://127.0.0.1:3000'; `$env:NEXT_TELEMETRY_DISABLED='1'; npm run dev *> '$frontendLog'"
    $frontendProcess = Start-Process -FilePath "powershell" -ArgumentList "-NoProfile", "-Command", $frontendCommand -PassThru -WindowStyle Hidden
    Set-Content -Path $frontendPid -Value $frontendProcess.Id
    Write-Output "Frontend started on http://127.0.0.1:3000"
}

Write-Output "Done. Logs: $LogDir\backend.log and $LogDir\frontend.log"
