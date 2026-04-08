$ErrorActionPreference = "SilentlyContinue"

$Root = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Root "logs"

function Stop-PidFile {
    param([string]$Name)
    $pidFile = Join-Path $LogDir "$Name.pid"
    if (Test-Path $pidFile) {
        $pid = Get-Content $pidFile | Select-Object -First 1
        if ($pid) {
            Stop-Process -Id ([int]$pid) -Force -ErrorAction SilentlyContinue
            Write-Output "Stopped $Name (pid $pid)"
        }
        Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
    }
}

function Stop-Port {
    param([int]$Port, [string]$Label)
    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($connection in $connections) {
        Stop-Process -Id $connection.OwningProcess -Force -ErrorAction SilentlyContinue
        Write-Output "Stopped $Label listener on port $Port (pid $($connection.OwningProcess))"
    }
}

Stop-PidFile "backend"
Stop-PidFile "frontend"
Stop-Port 8000 "backend"
Stop-Port 3000 "frontend"

Write-Output "Done."
