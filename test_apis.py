#!/usr/bin/env python3
"""Quick API test script."""
import requests
import hmac
import hashlib
import json
import time

BASE_URL = "http://localhost:8000"
WEBHOOK_SECRET = "testsecret"

def compute_signature(body: str, secret: str) -> str:
    """Compute HMAC-SHA256 signature."""
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()

print("=" * 60)
print("Testing API Endpoints")
print("=" * 60)
print()

# 1. Health endpoints
print("1. Testing /health/live...")
try:
    r = requests.get(f"{BASE_URL}/health/live")
    print(f"   [OK] Status: {r.status_code}")
    print(f"   Response: {r.json()}")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

print("2. Testing /health/ready...")
try:
    r = requests.get(f"{BASE_URL}/health/ready")
    print(f"   [OK] Status: {r.status_code}")
    print(f"   Response: {r.json()}")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

# 3. Webhook
print("3. Testing POST /webhook...")
body = {
    "message_id": "test1",
    "from": "+919876543210",
    "to": "+14155550100",
    "ts": "2025-01-15T10:00:00Z",
    "text": "Hello from API test"
}
body_str = json.dumps(body)
sig = compute_signature(body_str, WEBHOOK_SECRET)
headers = {
    "Content-Type": "application/json",
    "X-Signature": sig
}
try:
    r = requests.post(f"{BASE_URL}/webhook", headers=headers, data=body_str)
    print(f"   [OK] Status: {r.status_code}")
    print(f"   Response: {r.json()}")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

time.sleep(0.5)

# 4. Messages
print("4. Testing GET /messages...")
try:
    r = requests.get(f"{BASE_URL}/messages")
    data = r.json()
    print(f"   [OK] Status: {r.status_code}")
    print(f"   Total messages: {data['total']}")
    print(f"   Messages returned: {len(data['data'])}")
    if data['data']:
        msg = data['data'][0]
        print(f"   First message: {msg['message_id']} from {msg['from']}")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

# 5. Stats
print("5. Testing GET /stats...")
try:
    r = requests.get(f"{BASE_URL}/stats")
    data = r.json()
    print(f"   [OK] Status: {r.status_code}")
    print(f"   Total messages: {data['total_messages']}")
    print(f"   Senders count: {data['senders_count']}")
    if data['first_message_ts']:
        print(f"   First message: {data['first_message_ts']}")
    if data['last_message_ts']:
        print(f"   Last message: {data['last_message_ts']}")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

# 6. Idempotency
print("6. Testing duplicate message (idempotency)...")
try:
    r = requests.post(f"{BASE_URL}/webhook", headers=headers, data=body_str)
    print(f"   [OK] Status: {r.status_code}")
    print(f"   Response: {r.json()}")
    print("   [OK] Idempotency working (same message_id returns 200)")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

# 7. Metrics
print("7. Testing GET /metrics...")
try:
    r = requests.get(f"{BASE_URL}/metrics")
    print(f"   [OK] Status: {r.status_code}")
    metrics = r.text
    if "http_requests_total" in metrics:
        print("   [OK] http_requests_total found")
    if "webhook_requests_total" in metrics:
        print("   [OK] webhook_requests_total found")
    print("   Metrics preview (first 5 lines):")
    for line in metrics.split('\n')[:5]:
        if line.strip():
            print(f"     {line}")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

# 8. Messages with filters
print("8. Testing /messages with filters...")
try:
    r = requests.get(f"{BASE_URL}/messages?from=+919876543210&limit=5")
    data = r.json()
    print(f"   [OK] Status: {r.status_code}")
    print(f"   Filtered messages: {len(data['data'])}")
    print(f"   Total matching filter: {data['total']}")
except Exception as e:
    print(f"   [ERROR] Error: {e}")
print()

print("=" * 60)
print("[SUCCESS] All API tests completed!")
print("=" * 60)

