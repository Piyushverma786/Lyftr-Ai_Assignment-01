# Webhook API - Backend Assignment

A production-style FastAPI service for ingesting and managing WhatsApp-like messages with HMAC signature validation, idempotency, and comprehensive observability.

## Features

- ✅ **POST /webhook** - Ingest messages with HMAC-SHA256 signature validation
- ✅ **GET /messages** - Paginated and filterable message listing
- ✅ **GET /stats** - Message analytics and statistics
- ✅ **GET /health/live** - Liveness probe
- ✅ **GET /health/ready** - Readiness probe (checks DB and WEBHOOK_SECRET)
- ✅ **GET /metrics** - Prometheus-style metrics endpoint
- ✅ Structured JSON logging with request IDs
- ✅ Idempotent message ingestion (duplicate message_id handling)
- ✅ SQLite database with Docker volume persistence
- ✅ Environment-based configuration (12-factor app)

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Make (optional, but recommended)

### Running the Service

1. **Set environment variables and start the stack:**

```bash
export WEBHOOK_SECRET="testsecret"
export DATABASE_URL="sqlite:////data/app.db"
make up
```

Or manually:

```bash
docker compose up -d --build
```

2. **Wait for the service to be ready:**

```bash
sleep 10
curl http://localhost:8000/health/ready
```

3. **View logs:**

```bash
make logs
```

4. **Stop the service:**

```bash
make down
```

## API Endpoints

### POST /webhook

Ingest inbound WhatsApp-like messages with HMAC signature validation.

**Request Headers:**
- `Content-Type: application/json`
- `X-Signature: <hex HMAC-SHA256 of request body>`

**Request Body:**
```json
{
  "message_id": "m1",
  "from": "+919876543210",
  "to": "+14155550100",
  "ts": "2025-01-15T10:00:00Z",
  "text": "Hello"
}
```

**Response:**
- `200 OK`: `{"status": "ok"}` - Message ingested successfully
- `401 Unauthorized`: `{"detail": "invalid signature"}` - Invalid or missing signature
- `422 Unprocessable Entity`: Validation error details

**Example:**
```bash
# Compute signature (using helper script)
export WEBHOOK_SECRET="testsecret"
python3 compute_signature.py '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'

# Or using Python one-liner
python3 -c "
import hmac, hashlib, json
body = json.dumps({'message_id': 'm1', 'from': '+919876543210', 'to': '+14155550100', 'ts': '2025-01-15T10:00:00Z', 'text': 'Hello'})
sig = hmac.new(b'testsecret', body.encode(), hashlib.sha256).hexdigest()
print(sig)
"

# Send request
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Signature: <computed_signature>" \
  -d '{"message_id":"m1","from":"+919876543210","to":"+14155550100","ts":"2025-01-15T10:00:00Z","text":"Hello"}'
```

### GET /messages

List stored messages with pagination and filters.

**Query Parameters:**
- `limit` (int, optional): Number of results per page (1-100, default: 50)
- `offset` (int, optional): Pagination offset (default: 0)
- `from` (string, optional): Filter by sender phone number (exact match)
- `since` (string, optional): ISO-8601 UTC timestamp - only return messages with `ts >= since`
- `q` (string, optional): Free-text search in message text (case-insensitive)

**Response:**
```json
{
  "data": [
    {
      "message_id": "m2",
      "from": "+919876543210",
      "to": "+14155550100",
      "ts": "2025-01-15T09:00:00Z",
      "text": "Earlier"
    }
  ],
  "total": 4,
  "limit": 2,
  "offset": 0
}
```

**Examples:**
```bash
# Basic listing
curl "http://localhost:8000/messages"

# Pagination
curl "http://localhost:8000/messages?limit=10&offset=20"

# Filter by sender
curl "http://localhost:8000/messages?from=+919876543210"

# Filter by timestamp
curl "http://localhost:8000/messages?since=2025-01-15T09:30:00Z"

# Text search
curl "http://localhost:8000/messages?q=Hello"
```

### GET /stats

Get message statistics and analytics.

**Response:**
```json
{
  "total_messages": 123,
  "senders_count": 10,
  "messages_per_sender": [
    { "from": "+919876543210", "count": 50 },
    { "from": "+911234567890", "count": 30 }
  ],
  "first_message_ts": "2025-01-10T09:00:00Z",
  "last_message_ts": "2025-01-15T10:00:00Z"
}
```

**Example:**
```bash
curl "http://localhost:8000/stats"
```

### GET /health/live

Liveness probe - always returns 200 once the app is running.

### GET /health/ready

Readiness probe - returns 200 only if:
- Database is reachable and schema is applied
- `WEBHOOK_SECRET` environment variable is set

Otherwise returns 503.

### GET /metrics

Prometheus-style metrics endpoint.

**Metrics Exposed:**
- `http_requests_total{path, status}` - Total HTTP requests by path and status
- `webhook_requests_total{result}` - Webhook processing outcomes (created, duplicate, invalid_signature, validation_error)
- `request_latency_ms_bucket{le}` - Request latency histogram buckets

**Example:**
```bash
curl "http://localhost:8000/metrics"
```

## Configuration

All configuration is done via environment variables (12-factor app principle):

- `DATABASE_URL` (default: `sqlite:////data/app.db`) - SQLite database path
- `WEBHOOK_SECRET` (required) - Secret key for HMAC signature validation
- `LOG_LEVEL` (default: `INFO`) - Logging level (DEBUG, INFO, WARNING, ERROR)
- `API_HOST` (default: `0.0.0.0`) - API server host
- `API_PORT` (default: `8000`) - API server port

## Project Structure

```
.
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app, routes, middleware
│   ├── config.py             # Environment configuration
│   ├── models.py             # Database schema initialization
│   ├── storage.py            # Database operations
│   ├── logging_utils.py      # Structured JSON logging
│   └── metrics.py            # Prometheus metrics collection
├── tests/
│   ├── __init__.py
│   ├── test_webhook.py       # Webhook endpoint tests
│   ├── test_messages.py      # Messages endpoint tests
│   └── test_stats.py         # Stats endpoint tests
├── Dockerfile                # Multi-stage Docker build
├── docker-compose.yml        # Docker Compose configuration
├── Makefile                  # Convenience commands
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Design Decisions

### HMAC Signature Verification

The HMAC-SHA256 signature is computed as:
```
signature = hex(HMAC_SHA256(secret=WEBHOOK_SECRET, message=raw_request_body_bytes))
```

**Implementation:**
- The raw request body is read as bytes before JSON parsing
- Signature is verified using `hmac.compare_digest()` for constant-time comparison (prevents timing attacks)
- If `WEBHOOK_SECRET` is not set, the app fails to start (readiness probe returns 503)
- Invalid signatures return 401 without any database operations

**Location:** `app/main.py` - `verify_signature()` function

### Idempotency

Messages are idempotent based on `message_id` uniqueness:

**Implementation:**
- Database table has `message_id` as PRIMARY KEY
- First insert with a given `message_id` → status "created"
- Subsequent inserts with the same `message_id` → caught by SQLite `IntegrityError` → status "duplicate"
- Both cases return `200 OK` with `{"status": "ok"}` (idempotent behavior)
- No stack traces or errors exposed to the client

**Location:** `app/storage.py` - `insert_message()` function

### Pagination Contract

The `/messages` endpoint uses offset-based pagination:

**Implementation:**
- `limit`: 1-100 (default: 50)
- `offset`: >= 0 (default: 0)
- `total`: Total number of records matching filters (ignoring limit/offset)
- Ordering: `ORDER BY ts ASC, message_id ASC` (deterministic)
- Filters are applied before pagination, so `total` reflects filtered results

**Location:** `app/storage.py` - `get_messages()` function

### Statistics Endpoint

The `/stats` endpoint provides aggregated analytics:

**Implementation:**
- Uses SQL aggregations for performance
- `total_messages`: `COUNT(*)` from messages table
- `senders_count`: `COUNT(DISTINCT from_msisdn)`
- `messages_per_sender`: Top 10 senders by message count (sorted DESC)
- `first_message_ts` / `last_message_ts`: `MIN(ts)` / `MAX(ts)`
- Returns `null` for timestamps if no messages exist

**Location:** `app/storage.py` - `get_stats()` function

### Metrics

Prometheus-style metrics are collected in-memory:

**Implementation:**
- Thread-safe metrics collector using locks
- Counters for HTTP requests and webhook outcomes
- Latency histogram with buckets: 100ms, 500ms, 1000ms, 5000ms, +Inf
- Metrics are exposed in Prometheus text format at `/metrics`
- For production, consider using `prometheus-client` library for more advanced features

**Location:** `app/metrics.py` - `MetricsCollector` class

### Structured Logging

All logs are emitted as JSON (one line per log entry):

**Implementation:**
- Custom JSON formatter that outputs structured logs
- Required fields: `ts`, `level`, `request_id`, `method`, `path`, `status`, `latency_ms`
- For `/webhook` requests: also includes `message_id`, `dup`, `result`
- Request IDs are generated using UUID4
- Logs are written to stdout (Docker-friendly)

**Location:** `app/logging_utils.py` - `JSONFormatter` class

## Testing

Run tests with:

```bash
make test
```

Or manually:

```bash
# Start the service first
make up
sleep 10

# Run tests
pytest tests/ -v
```

## Makefile Targets

- `make up` - Start the service with Docker Compose
- `make down` - Stop the service and remove volumes
- `make logs` - Follow service logs
- `make test` - Run test suite
- `make clean` - Stop service, remove volumes, and clean up data directory

## Database Schema

```sql
CREATE TABLE IF NOT EXISTS messages (
    message_id TEXT PRIMARY KEY,
    from_msisdn TEXT NOT NULL,
    to_msisdn TEXT NOT NULL,
    ts TEXT NOT NULL,  -- ISO-8601 UTC string
    text TEXT,
    created_at TEXT NOT NULL  -- server time ISO-8601
);

CREATE INDEX IF NOT EXISTS idx_from_msisdn ON messages(from_msisdn);
CREATE INDEX IF NOT EXISTS idx_ts ON messages(ts);
```

## Setup Used

This assignment was completed using:
- **VSCode** with Cursor AI assistant
- **Python 3.11** with FastAPI framework
- **Docker** for containerization
- **SQLite** for data persistence

## License

This is an assignment submission for Lyftr AI.

