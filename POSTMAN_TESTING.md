# Postman Testing Guide

## Service Information
- **Base URL**: `http://localhost:8000`
- **WEBHOOK_SECRET**: `testsecret`

## Endpoints to Test

### 1. Health Check - Liveness
- **Method**: GET
- **URL**: `http://localhost:8000/health/live`
- **Expected Response**: `200 OK` with `{"status": "ok"}`

### 2. Health Check - Readiness
- **Method**: GET
- **URL**: `http://localhost:8000/health/ready`
- **Expected Response**: `200 OK` with `{"status": "ok"}`

### 3. POST /webhook

#### Step 1: Compute HMAC Signature

You need to compute the HMAC-SHA256 signature of the request body.

**Using Python (one-liner):**
```python
import hmac, hashlib, json
body = '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
sig = hmac.new(b'testsecret', body.encode(), hashlib.sha256).hexdigest()
print(sig)
```

**Or use the helper script:**
```bash
python compute_signature.py '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
```

#### Step 2: Send Request in Postman

- **Method**: POST
- **URL**: `http://localhost:8000/webhook`
- **Headers**:
  - `Content-Type`: `application/json`
  - `X-Signature`: `<computed_signature>`
- **Body** (raw JSON):
```json
{
  "message_id": "m1",
  "from": "+919876543210",
  "to": "+14155550100",
  "ts": "2025-01-15T10:00:00Z",
  "text": "Hello"
}
```

**Expected Response**: `200 OK` with `{"status": "ok"}`

**Test Cases:**
1. **Valid request** - Should return 200
2. **Invalid signature** - Change X-Signature to "invalid" → Should return 401
3. **Missing signature** - Remove X-Signature header → Should return 401
4. **Invalid payload** - Change "from" to "invalid" → Should return 422
5. **Duplicate message_id** - Send same message_id again → Should return 200 (idempotent)

### 4. GET /messages

- **Method**: GET
- **URL**: `http://localhost:8000/messages`

**Query Parameters (optional):**
- `limit`: Number of results (1-100, default: 50)
- `offset`: Pagination offset (default: 0)
- `from`: Filter by sender phone number (e.g., `+919876543210`)
- `since`: ISO-8601 timestamp filter (e.g., `2025-01-15T09:30:00Z`)
- `q`: Text search query (e.g., `Hello`)

**Example URLs:**
- Basic: `http://localhost:8000/messages`
- With pagination: `http://localhost:8000/messages?limit=10&offset=0`
- Filter by sender: `http://localhost:8000/messages?from=+919876543210`
- Filter by time: `http://localhost:8000/messages?since=2025-01-15T09:30:00Z`
- Text search: `http://localhost:8000/messages?q=Hello`

**Expected Response**: `200 OK` with JSON containing `data`, `total`, `limit`, `offset`

### 5. GET /stats

- **Method**: GET
- **URL**: `http://localhost:8000/stats`

**Expected Response**: `200 OK` with JSON containing:
```json
{
  "total_messages": 123,
  "senders_count": 10,
  "messages_per_sender": [
    {"from": "+919876543210", "count": 50}
  ],
  "first_message_ts": "2025-01-10T09:00:00Z",
  "last_message_ts": "2025-01-15T10:00:00Z"
}
```

### 6. GET /metrics

- **Method**: GET
- **URL**: `http://localhost:8000/metrics`

**Expected Response**: `200 OK` with Prometheus-style text metrics including:
- `http_requests_total{path="...", status="..."}`
- `webhook_requests_total{result="..."}`
- `request_latency_ms_bucket{le="..."}`

## Quick Test Sequence

1. **Check health**: `GET http://localhost:8000/health/ready`
2. **Send a webhook message**: `POST http://localhost:8000/webhook` (with signature)
3. **List messages**: `GET http://localhost:8000/messages`
4. **Check stats**: `GET http://localhost:8000/stats`
5. **View metrics**: `GET http://localhost:8000/metrics`

## Viewing Logs

To see structured JSON logs:
```bash
docker compose logs -f api
```

Or using Makefile:
```bash
make logs
```

