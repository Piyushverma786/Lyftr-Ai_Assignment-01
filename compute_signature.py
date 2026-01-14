#!/usr/bin/env python3
"""Helper script to compute HMAC signature for webhook requests."""
import hmac
import hashlib
import json
import sys
import os

if len(sys.argv) < 2:
    print("Usage: python compute_signature.py '<json_body>' [secret]")
    print("Example: python compute_signature.py '{\"message_id\":\"m1\",\"from\":\"+919876543210\",\"to\":\"+14155550100\",\"ts\":\"2025-01-15T10:00:00Z\",\"text\":\"Hello\"}'")
    sys.exit(1)

body = sys.argv[1]
secret = sys.argv[2] if len(sys.argv) > 2 else os.getenv("WEBHOOK_SECRET", "testsecret")

# Validate JSON
try:
    json.loads(body)
except json.JSONDecodeError:
    print("Error: Invalid JSON", file=sys.stderr)
    sys.exit(1)

signature = hmac.new(
    secret.encode(),
    body.encode(),
    hashlib.sha256
).hexdigest()

print(signature)

