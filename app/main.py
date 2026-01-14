"""FastAPI application with webhook endpoints."""
import hmac
import hashlib
import logging
import time
from typing import Optional
from fastapi import FastAPI, Request, Response, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from datetime import datetime

from app.config import settings
from app.models import init_db, check_db_connection
from app.storage import insert_message, get_messages, get_stats
from app.logging_utils import setup_logging, get_request_id, log_request
from app.metrics import metrics


# Setup logging
setup_logging()

# Initialize database
init_db(settings.DATABASE_URL)

# Create FastAPI app
app = FastAPI(title="Webhook API", version="1.0.0")


# Middleware for request logging and metrics
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Middleware to log requests and collect metrics."""
    request_id = get_request_id()
    start_time = time.time()
    
    response = await call_next(request)
    
    latency_ms = (time.time() - start_time) * 1000
    metrics.record_latency(latency_ms)
    metrics.record_http_request(request.url.path, response.status_code)
    
    log_request(request, request_id, response.status_code, latency_ms)
    
    return response


# Pydantic models
class WebhookMessage(BaseModel):
    """Webhook message payload."""
    message_id: str = Field(..., min_length=1)
    from_: str = Field(..., alias="from")
    to: str
    ts: str
    text: Optional[str] = Field(None, max_length=4096)
    
    @field_validator("from_", "to")
    @classmethod
    def validate_phone_number(cls, v):
        """Validate E.164-like phone number format."""
        if not v.startswith("+") or not v[1:].isdigit():
            raise ValueError("Phone number must be in E.164 format (start with +, followed by digits)")
        return v
    
    @field_validator("ts")
    @classmethod
    def validate_timestamp(cls, v):
        """Validate ISO-8601 UTC timestamp."""
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
            if not v.endswith("Z"):
                raise ValueError("Timestamp must end with Z")
            return v
        except ValueError as e:
            raise ValueError(f"Invalid ISO-8601 timestamp: {e}")


class WebhookResponse(BaseModel):
    """Webhook response."""
    status: str


class MessagesResponse(BaseModel):
    """Messages list response."""
    data: list[dict]
    total: int
    limit: int
    offset: int


class StatsResponse(BaseModel):
    """Stats response."""
    total_messages: int
    senders_count: int
    messages_per_sender: list[dict]
    first_message_ts: Optional[str]
    last_message_ts: Optional[str]


def verify_signature(body: bytes, signature: str) -> bool:
    """Verify HMAC-SHA256 signature."""
    if not settings.WEBHOOK_SECRET:
        return False
    
    expected_signature = hmac.new(
        settings.WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected_signature, signature)


@app.post("/webhook", response_model=WebhookResponse)
async def webhook(request: Request):
    """Ingest inbound WhatsApp-like messages with HMAC signature validation."""
    # Get raw body for signature verification
    body_bytes = await request.body()
    
    # Check signature
    signature_header = request.headers.get("X-Signature")
    if not signature_header or not verify_signature(body_bytes, signature_header):
        metrics.record_webhook_result("invalid_signature")
        logger = logging.getLogger()
        log_record = logging.LogRecord(
            name=logger.name,
            level=logging.ERROR,
            pathname="",
            lineno=0,
            msg="Invalid signature",
            args=(),
            exc_info=None,
        )
        log_record.request_id = get_request_id()
        log_record.method = request.method
        log_record.path = request.url.path
        log_record.status = 401
        logger.handle(log_record)
        raise HTTPException(status_code=401, detail="invalid signature")
    
    # Parse JSON body
    try:
        import json
        data = json.loads(body_bytes.decode())
        message = WebhookMessage(**data)
    except Exception as e:
        metrics.record_webhook_result("validation_error")
        raise HTTPException(status_code=422, detail=str(e))
    
    # Insert message (idempotent)
    result = insert_message(
        message_id=message.message_id,
        from_msisdn=message.from_,
        to_msisdn=message.to,
        ts=message.ts,
        text=message.text,
    )
    
    # Log with extra fields
    request_id = get_request_id()
    logger = logging.getLogger()
    log_record = logging.LogRecord(
        name=logger.name,
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg="",
        args=(),
        exc_info=None,
    )
    log_record.request_id = request_id
    log_record.method = request.method
    log_record.path = request.url.path
    log_record.status = 200
    log_record.message_id = message.message_id
    log_record.dup = result["status"] == "duplicate"
    log_record.result = result["status"]
    logger.handle(log_record)
    
    # Record metrics
    metrics.record_webhook_result(result["status"])
    
    return WebhookResponse(status="ok")


@app.get("/messages", response_model=MessagesResponse)
async def list_messages(
    limit: int = 50,
    offset: int = 0,
    from_: Optional[str] = Query(None, alias="from"),
    since: Optional[str] = None,
    q: Optional[str] = None,
):
    """List messages with pagination and filters."""
    # Validate parameters
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")
    if offset < 0:
        raise HTTPException(status_code=400, detail="offset must be >= 0")
    
    messages, total = get_messages(
        limit=limit,
        offset=offset,
        from_msisdn=from_,
        since=since,
        q=q,
    )
    
    return MessagesResponse(
        data=messages,
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/stats", response_model=StatsResponse)
async def stats():
    """Get message statistics."""
    stats_data = get_stats()
    return StatsResponse(**stats_data)


@app.get("/health/live")
async def health_live():
    """Liveness probe - always returns 200 once app is running."""
    return {"status": "ok"}


@app.get("/health/ready")
async def health_ready():
    """Readiness probe - checks DB and WEBHOOK_SECRET."""
    if not settings.validate():
        return Response(
            content='{"status": "not ready"}',
            status_code=503,
            media_type="application/json"
        )
    
    if not check_db_connection(settings.DATABASE_URL):
        return Response(
            content='{"status": "not ready"}',
            status_code=503,
            media_type="application/json"
        )
    
    return {"status": "ok"}


@app.get("/metrics")
async def metrics_endpoint():
    """Prometheus-style metrics endpoint."""
    return Response(
        content=metrics.get_metrics(),
        media_type="text/plain"
    )

