#!/bin/bash
# Quick verification script for the webhook API

set -e

echo "Setting environment variables..."
export WEBHOOK_SECRET="testsecret"
export DATABASE_URL="sqlite:////data/app.db"

echo "Starting services..."
docker compose up -d --build

echo "Waiting for service to be ready..."
sleep 10

echo "Testing health endpoints..."
curl -sf http://localhost:8000/health/live || (echo "Liveness check failed!" && exit 1)
curl -sf http://localhost:8000/health/ready || (echo "Readiness check failed!" && exit 1)

echo "Computing signature for test message..."
BODY='{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
SIG=$(python3 -c "import hmac, hashlib; print(hmac.new(b'testsecret', b'$BODY', hashlib.sha256).hexdigest())")

echo "Testing webhook endpoint..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" \
  -H "Content-Type: application/json" \
  -H "X-Signature: $SIG" \
  -d "$BODY" \
  http://localhost:8000/webhook)

if [ "$HTTP_CODE" = "200" ]; then
    echo "✅ Webhook test passed (HTTP $HTTP_CODE)"
else
    echo "❌ Webhook test failed (HTTP $HTTP_CODE)"
    exit 1
fi

echo "Testing /messages endpoint..."
curl -sf http://localhost:8000/messages | python3 -m json.tool > /dev/null || (echo "Messages endpoint failed!" && exit 1)

echo "Testing /stats endpoint..."
curl -sf http://localhost:8000/stats | python3 -m json.tool > /dev/null || (echo "Stats endpoint failed!" && exit 1)

echo "Testing /metrics endpoint..."
curl -sf http://localhost:8000/metrics | grep -q "http_requests_total" || (echo "Metrics endpoint missing required metrics!" && exit 1)

echo "✅ All basic checks passed!"
echo ""
echo "To view logs: make logs"
echo "To stop: make down"

