# How to Test POST /webhook Endpoint

## Overview
The `/webhook` endpoint requires:
1. **HMAC-SHA256 signature** in the `X-Signature` header
2. **JSON body** with message data
3. **Content-Type: application/json** header

## Step-by-Step Guide

### Step 1: Prepare Your Message Body

Create a JSON payload:
```json
{
  "message_id": "m1",
  "from": "+919876543210",
  "to": "+14155550100",
  "ts": "2025-01-15T10:00:00Z",
  "text": "Hello"
}
```

### Step 2: Compute HMAC Signature

The signature is computed as:
```
HMAC-SHA256(secret=WEBHOOK_SECRET, message=raw_json_body)
```

**Using Python:**
```python
import hmac
import hashlib
import json

body = {
    "message_id": "m1",
    "from": "+919876543210",
    "to": "+14155550100",
    "ts": "2025-01-15T10:00:00Z",
    "text": "Hello"
}

body_str = json.dumps(body)
secret = "testsecret"
signature = hmac.new(secret.encode(), body_str.encode(), hashlib.sha256).hexdigest()
print(signature)
```

**Using the helper script:**
```bash
python compute_signature.py '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
```

### Step 3: Make the Request

## Option A: Using cURL

```bash
# First, compute the signature
BODY='{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
SIG=$(python compute_signature.py "$BODY" testsecret)

# Then make the request
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Signature: $SIG" \
  -d "$BODY"
```

**Expected Response:**
```json
{"status": "ok"}
```

## Option B: Using Postman

1. **Method**: POST
2. **URL**: `http://localhost:8000/webhook`
3. **Headers**:
   - `Content-Type`: `application/json`
   - `X-Signature`: `<paste computed signature here>`
4. **Body** (select "raw" and "JSON"):
   ```json
   {
     "message_id": "m1",
     "from": "+919876543210",
     "to": "+14155550100",
     "ts": "2025-01-15T10:00:00Z",
     "text": "Hello"
   }
   ```

**To compute signature in Postman:**
- Use Pre-request Script (JavaScript):
```javascript
const body = pm.request.body.raw;
const secret = "testsecret";
const signature = CryptoJS.HmacSHA256(body, secret).toString();
pm.request.headers.add({
    key: "X-Signature",
    value: signature
});
```

## Option C: Using Python requests

```python
import requests
import hmac
import hashlib
import json

BASE_URL = "http://localhost:8000"
WEBHOOK_SECRET = "testsecret"

# Prepare body
body = {
    "message_id": "m1",
    "from": "+919876543210",
    "to": "+14155550100",
    "ts": "2025-01-15T10:00:00Z",
    "text": "Hello"
}

body_str = json.dumps(body)

# Compute signature
signature = hmac.new(
    WEBHOOK_SECRET.encode(),
    body_str.encode(),
    hashlib.sha256
).hexdigest()

# Make request
headers = {
    "Content-Type": "application/json",
    "X-Signature": signature
}

response = requests.post(
    f"{BASE_URL}/webhook",
    headers=headers,
    data=body_str
)

print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
```

## Option D: Using PowerShell

```powershell
$body = '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
$sig = python compute_signature.py $body testsecret

$headers = @{
    "Content-Type" = "application/json"
    "X-Signature" = $sig.Trim()
}

$response = Invoke-WebRequest -Uri "http://localhost:8000/webhook" -Method POST -Headers $headers -Body $body
Write-Host "Status: $($response.StatusCode)"
Write-Host "Response: $($response.Content)"
```

## Test Cases

### 1. Valid Request
- **Expected**: `200 OK` with `{"status": "ok"}`
- **Message inserted**: Yes

### 2. Invalid Signature
- **Change**: Use wrong signature (e.g., "invalid")
- **Expected**: `401 Unauthorized` with `{"detail": "invalid signature"}`
- **Message inserted**: No

### 3. Missing Signature
- **Change**: Remove `X-Signature` header
- **Expected**: `401 Unauthorized` with `{"detail": "invalid signature"}`
- **Message inserted**: No

### 4. Invalid Payload
- **Change**: Invalid phone number (e.g., `"from": "invalid"`)
- **Expected**: `422 Unprocessable Entity` with validation error
- **Message inserted**: No

### 5. Duplicate Message ID (Idempotency)
- **Action**: Send same `message_id` twice with valid signature
- **Expected**: Both return `200 OK` with `{"status": "ok"}`
- **Message inserted**: Only once (idempotent)

## Quick Test Script

Run this to test the webhook:

```bash
python test_apis.py
```

Or use the interactive Python script:

```python
python -c "
import requests, hmac, hashlib, json
body = {'message_id':'test123','from':'+919876543210','to':'+14155550100','ts':'2025-01-15T10:00:00Z','text':'Test message'}
body_str = json.dumps(body)
sig = hmac.new(b'testsecret', body_str.encode(), hashlib.sha256).hexdigest()
r = requests.post('http://localhost:8000/webhook', headers={'Content-Type':'application/json','X-Signature':sig}, data=body_str)
print(f'Status: {r.status_code}')
print(f'Response: {r.json()}')
"
```

## Troubleshooting

### Error: 401 Unauthorized
- **Cause**: Invalid or missing signature
- **Fix**: Recompute signature with exact body string (no extra spaces/formatting)

### Error: 422 Unprocessable Entity
- **Cause**: Invalid payload format
- **Fix**: Check:
  - `message_id`: non-empty string
  - `from`/`to`: E.164 format (+ followed by digits)
  - `ts`: ISO-8601 UTC with Z suffix
  - `text`: optional, max 4096 chars

### Signature Mismatch
- **Important**: Use the **exact raw JSON string** (no formatting)
- The body used for signature must match the request body byte-for-byte

## Verify Message Was Inserted

After successful webhook call, check:
```bash
curl http://localhost:8000/messages
```

Or:
```bash
curl http://localhost:8000/stats
```

