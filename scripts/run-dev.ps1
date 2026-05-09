param(
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8000,
    [string]$App = "app.main:app",
    [switch]$NoReload,
    [switch]$SkipSync
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Resolve-Path (Join-Path $ScriptDir "..")
Set-Location $ProjectRoot

function Import-EnvFile {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }

    Get-Content -LiteralPath $Path -Encoding UTF8 | ForEach-Object {
        $Line = $_.Trim()
        if (-not $Line -or $Line.StartsWith("#") -or -not $Line.Contains("=")) {
            return
        }

        $Parts = $Line.Split("=", 2)
        $Name = $Parts[0].Trim()
        $Value = $Parts[1].Trim().Trim('"').Trim("'")
        if ($Name -and -not [Environment]::GetEnvironmentVariable($Name, "Process")) {
            [Environment]::SetEnvironmentVariable($Name, $Value, "Process")
        }
    }
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw "uv was not found. Install uv first, then rerun this script."
}

if (Test-Path -LiteralPath ".env") {
    Import-EnvFile ".env"
} else {
    Import-EnvFile ".env.example"
}

if (-not $env:DATABASE_URL) {
    $env:DATABASE_URL = "sqlite:///./data/dev.db"
}

if ($env:DATABASE_URL.StartsWith("sqlite:///")) {
    New-Item -ItemType Directory -Force -Path "data" | Out-Null
}

if ($App -eq "app.main:app" -and -not (Test-Path -LiteralPath "app/main.py")) {
    throw "Default ASGI entry app/main.py was not found. Create app.main:app or pass -App with the current entry point."
}

if (-not $SkipSync) {
    uv sync
}

$UvicornArgs = @($App, "--host", $BindHost, "--port", $Port.ToString())
if (-not $NoReload) {
    $UvicornArgs += "--reload"
}

uv run uvicorn @UvicornArgs
