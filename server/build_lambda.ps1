# Build the coordinate-backend Lambda deployment ZIP.
#
# Requirements: uv  https://docs.astral.sh/uv/
#               Docker Desktop (running)
#
# Usage (from the server/ directory):
#   .\build_lambda.ps1
#
# Output: server\dist\coordinate-backend.zip
#
# The package is built inside a linux/amd64 container so the compiled
# dependencies (psycopg-binary etc.) match the Lambda runtime exactly.

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$Dist = "dist"
$Zip  = Join-Path $Dist "coordinate-backend.zip"
$Req  = "requirements-lambda.txt"

# Single bash command passed as a variable to avoid PowerShell quoting conflicts
# with the inner single-quoted strings used by bash.
$BashCmd = (
    'apt-get update -qq && apt-get install -y -qq zip && ' +
    'pip install --no-cache-dir -q -t /tmp/pkg -r /src/requirements-lambda.txt && ' +
    'cp /src/lambda_function.py /src/app.py /src/extensions.py /src/migrate_handler.py /src/auth_utils.py /tmp/pkg/ && ' +
    'cp -r /src/models /src/migrations /src/routes /src/utils /tmp/pkg/ && ' +
    'find /tmp/pkg -type d -name __pycache__ -exec rm -rf {} + || true && ' +
    'cd /tmp/pkg && zip -r /dist/coordinate-backend.zip .'
)

try {
    New-Item -ItemType Directory -Force -Path $Dist | Out-Null
    if (Test-Path $Zip) { Remove-Item -Force $Zip }

    Write-Host "-> Exporting runtime requirements from uv.lock..."
    uv export --no-dev --no-hashes --output-file $Req

    Write-Host "-> Building linux/amd64 Lambda package via Docker..."
    docker run --rm `
        --platform linux/amd64 `
        -v "${PSScriptRoot}:/src:ro" `
        -v "${PSScriptRoot}\${Dist}:/dist" `
        python:3.13-slim `
        bash -c $BashCmd

    Write-Host "-> Done: $Zip"
    $Item = Get-Item $Zip
    Write-Host ("   Size: {0:N2} MB compressed" -f ($Item.Length / 1MB))
}
finally {
    if (Test-Path $Req) { Remove-Item -Force $Req }
}
