$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$projectFile = "src\backend\Tubitak.Api\Tubitak.Api.csproj"

$appUrl = "http://localhost:5080/"
$healthUrl = "${appUrl}api/analysis/health"

$logDirectory = Join-Path $projectRoot ".miss"

# Backend'in calisip calismadigini kontrol eder.
function Test-Backend {
    try {
        $response = Invoke-RestMethod `
            -Uri $healthUrl `
            -TimeoutSec 2

        return (
            $response.status -eq "healthy" -and
            $response.service -eq "Tubitak API"
        )
    }
    catch {
        return $false
    }
}

try {
    # Backend zaten calisiyorsa tekrar baslatmaz.
    if (-not (Test-Backend)) {

        New-Item `
            -ItemType Directory `
            -Path $logDirectory `
            -Force | Out-Null

        $backend = Start-Process `
            -FilePath "dotnet" `
            -ArgumentList @(
                "run",
                "--project",
                $projectFile,
                "--no-launch-profile",
                "--urls",
                "http://localhost:5080"
            ) `
            -WorkingDirectory $projectRoot `
            -WindowStyle Hidden `
            -RedirectStandardOutput (
                Join-Path $logDirectory "backend.log"
            ) `
            -RedirectStandardError (
                Join-Path $logDirectory "backend-error.log"
            ) `
            -PassThru

        # Backend hazir olana kadar kontrol eder.
        $ready = $false

        for ($i = 0; $i -lt 60; $i++) {
            if (Test-Backend) {
                $ready = $true
                break
            }

            if ($backend.HasExited) {
                break
            }

            Start-Sleep -Seconds 1
        }

        if (-not $ready) {
            throw "Backend could not be started."
        }
    }

    # Chrome kurulum konumlarini kontrol eder.
    $chromePaths = @(
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
        "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
    )

    $chrome = $chromePaths |
        Where-Object { Test-Path $_ } |
        Select-Object -First 1

    # Uygulamayi bagimsiz pencere gorunumunde acar.
    if ($chrome) {
        Start-Process `
            -FilePath $chrome `
            -ArgumentList "--app=$appUrl"
    }
    else {
        Start-Process $appUrl
    }
}
catch {
    Add-Type -AssemblyName System.Windows.Forms

    [System.Windows.Forms.MessageBox]::Show(
        "MISS could not be started.`n$($_.Exception.Message)`nLogs: $logDirectory",
        "MISS",
        "OK",
        "Error"
    ) | Out-Null
}