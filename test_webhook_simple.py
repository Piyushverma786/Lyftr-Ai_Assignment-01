#!/usr/bin/env python3
"""Simple script to test POST /webhook endpoint."""
import requests
import hmac
import hashlib
import json

BASE_URL = "http://localhost:8000"
WEBHOOK_SECRET = "testsecret"

print("=" * 60)
print("Testing POST /webhook Endpoint")
print("=" * 60)
print()

# Prepare message
message = {
    "message_id": "test_webhook_001",
    "from": "+919876543210",
    "to": "+14155550100",
    "ts": "2025-01-15T10:00:00Z",
    "text": "Hello from webhook test!"
}

print("1. Message to send:")
print(json.dumps(message, indent=2))
print()

# Convert to JSON string
body_str = json.dumps(message)

# Compute HMAC signature
print("2. Computing HMAC signature...")
signature = hmac.new(
    WEBHOOK_SECRET.encode(),
    body_str.encode(),
    hashlib.sha256
).hexdigest()
print(f"   Signature: {signature}")
print()

# Prepare headers
headers = {
    "Content-Type": "application/json",
    "X-Signature": signature
}

print("3. Sending POST request to /webhook...")
try:
    response = requests.post(
        f"{BASE_URL}/webhook",
        headers=headers,
        data=body_str
    )
    
    print(f"   Status Code: {response.status_code}")
    print(f"   Response: {response.json()}")
    
    if response.status_code == 200:
        print("   [SUCCESS] Message sent successfully!")
    else:
        print(f"   [ERROR] Request failed with status {response.status_code}")
        
except Exception as e:
    print(f"   [ERROR] {e}")
print()

# Verify message was inserted
print("4. Verifying message was inserted...")
try:
    response = requests.get(f"{BASE_URL}/messages")
    data = response.json()
    
    # Check if our message is in the list
    message_found = any(
        msg["message_id"] == message["message_id"] 
        for msg in data["data"]
    )
    
    if message_found:
        print(f"   [SUCCESS] Message found in database!")
        print(f"   Total messages: {data['total']}")
    else:
        print(f"   [WARNING] Message not found (may need to check filters)")
        
except Exception as e:
    print(f"   [ERROR] {e}")

print()
print("=" * 60)
print("Test Complete!")
print("=" * 60)

