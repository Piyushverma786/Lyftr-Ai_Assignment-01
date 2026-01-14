"""Structured JSON logging utilities."""
import json
import logging
import sys
import time
import uuid
from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import Request
from app.config import settings


class JSONFormatter(logging.Formatter):
    """Custom formatter that outputs JSON logs."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "message": record.getMessage(),
        }
        
        # Add extra fields if present
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        if hasattr(record, "method"):
            log_data["method"] = record.method
        if hasattr(record, "path"):
            log_data["path"] = record.path
        if hasattr(record, "status"):
            log_data["status"] = record.status
        if hasattr(record, "latency_ms"):
            log_data["latency_ms"] = record.latency_ms
        if hasattr(record, "message_id"):
            log_data["message_id"] = record.message_id
        if hasattr(record, "dup"):
            log_data["dup"] = record.dup
        if hasattr(record, "result"):
            log_data["result"] = record.result
        
        return json.dumps(log_data)


def setup_logging() -> None:
    """Configure logging with JSON formatter."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
    logger.handlers = [handler]


def get_request_id() -> str:
    """Generate a unique request ID."""
    return str(uuid.uuid4())


def log_request(
    request: Request,
    request_id: str,
    status: int,
    latency_ms: float,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    """Log a request with structured JSON format."""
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
    log_record.status = status
    log_record.latency_ms = round(latency_ms, 2)
    
    if extra:
        for key, value in extra.items():
            setattr(log_record, key, value)
    
    logger.handle(log_record)

