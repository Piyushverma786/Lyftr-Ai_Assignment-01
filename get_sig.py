import hmac
import hashlib

body = '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
secret = "testsecret"

sig = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
print(sig)

