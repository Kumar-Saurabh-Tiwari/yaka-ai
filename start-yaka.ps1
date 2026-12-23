$ErrorActionPreference = "Stop"

$dockerBin = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin"
$docker = Join-Path $dockerBin "docker.exe"

if (-not (Test-Path $docker)) {
    throw "Docker CLI not found at $docker. Start Docker Desktop or install Docker Desktop."
}

$env:PATH = "$dockerBin;$env:PATH"

Write-Host "Checking Docker Desktop engine..." -ForegroundColor Cyan
& $docker info *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker engine is unavailable. Start Docker Desktop and enable WSL 2."
}

Set-Location $PSScriptRoot
& $docker compose up --build -d
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose failed."
}

$healthUrl = "http://localhost:8000/health"
for ($attempt = 1; $attempt -le 60; $attempt++) {
    try {
        $health = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2
        if ($health.status -eq "ok") {
            Write-Host "YAKA.AI is ready: $healthUrl" -ForegroundColor Green
            Write-Host "API documentation: http://localhost:8000/docs"
            & $docker compose ps
            exit 0
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}

throw "Backend did not become healthy within 120 seconds. Run 'docker compose logs backend postgres'."
