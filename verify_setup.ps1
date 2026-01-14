# Quick verification script for the webhook API (PowerShell version)

$ErrorActionPreference = "Stop"

Write-Host "Setting environment variables..."
$env:WEBHOOK_SECRET = "testsecret"
$env:DATABASE_URL = "sqlite:////data/app.db"

Write-Host "Starting services..."
docker compose up -d --build

Write-Host "Waiting for service to be ready..."
Start-Sleep -Seconds 10

Write-Host "Testing health endpoints..."
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health/live" -UseBasicParsing
    if ($response.StatusCode -eq 200) {
        Write-Host "✅ Liveness check passed"
    } else {
        Write-Host "❌ Liveness check failed (HTTP $($response.StatusCode))"
        exit 1
    }
} catch {
    Write-Host "❌ Liveness check failed: $_"
    exit 1
}

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health/ready" -UseBasicParsing
    if ($response.StatusCode -eq 200) {
        Write-Host "✅ Readiness check passed"
    } else {
        Write-Host "❌ Readiness check failed (HTTP $($response.StatusCode))"
        exit 1
    }
} catch {
    Write-Host "❌ Readiness check failed: $_"
    exit 1
}

Write-Host "Computing signature for test message..."
$body = '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
$sig = python -c "import hmac, hashlib; print(hmac.new(b'testsecret', b'$body', hashlib.sha256).hexdigest())"

Write-Host "Testing webhook endpoint..."
$headers = @{
    "Content-Type" = "application/json"
    "X-Signature" = $sig
}
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/webhook" -Method POST -Headers $headers -Body $body -UseBasicParsing
    if ($response.StatusCode -eq 200) {
        Write-Host "✅ Webhook test passed (HTTP $($response.StatusCode))"
    } else {
        Write-Host "❌ Webhook test failed (HTTP $($response.StatusCode))"
        exit 1
    }
} catch {
    Write-Host "❌ Webhook test failed: $_"
    exit 1
}

Write-Host "Testing /messages endpoint..."
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/messages" -UseBasicParsing
    $json = $response.Content | ConvertFrom-Json
    Write-Host "✅ Messages endpoint test passed"
} catch {
    Write-Host "❌ Messages endpoint failed: $_"
    exit 1
}

Write-Host "Testing /stats endpoint..."
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/stats" -UseBasicParsing
    $json = $response.Content | ConvertFrom-Json
    Write-Host "✅ Stats endpoint test passed"
} catch {
    Write-Host "❌ Stats endpoint failed: $_"
    exit 1
}

Write-Host "Testing /metrics endpoint..."
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/metrics" -UseBasicParsing
    if ($response.Content -match "http_requests_total") {
        Write-Host "✅ Metrics endpoint test passed"
    } else {
        Write-Host "❌ Metrics endpoint missing required metrics!"
        exit 1
    }
} catch {
    Write-Host "❌ Metrics endpoint failed: $_"
    exit 1
}

Write-Host ""
Write-Host "✅ All basic checks passed!"
Write-Host ""
Write-Host "To view logs: docker compose logs -f api"
Write-Host "To stop: docker compose down -v"

