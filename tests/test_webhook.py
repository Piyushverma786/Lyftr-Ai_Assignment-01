"""Tests for /webhook endpoint."""
import hmac
import hashlib
import json
import pytest
import requests
import os
import tempfile
import sqlite3
from pathlib import Path


BASE_URL = "http://localhost:8000"
WEBHOOK_SECRET = "testsecret"


def compute_signature(body: str, secret: str) -> str:
    """Compute HMAC-SHA256 signature."""
    return hmac.new(
        secret.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()


def test_webhook_missing_signature():
    """Test webhook with missing signature returns 401."""
    body = {
        "message_id": "m1",
        "from": "+919876543210",
        "to": "+14155550100",
        "ts": "2025-01-15T10:00:00Z",
        "text": "Hello"
    }
    
    response = requests.post(
        f"{BASE_URL}/webhook",
        json=body,
        headers={"Content-Type": "application/json"}
    )
    
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid signature"


def test_webhook_invalid_signature():
    """Test webhook with invalid signature returns 401."""
    body = {
        "message_id": "m1",
        "from": "+919876543210",
        "to": "+14155550100",
        "ts": "2025-01-15T10:00:00Z",
        "text": "Hello"
    }
    
    response = requests.post(
        f"{BASE_URL}/webhook",
        json=body,
        headers={
            "Content-Type": "application/json",
            "X-Signature": "invalid_signature"
        }
    )
    
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid signature"


def test_webhook_valid_insert():
    """Test webhook with valid signature inserts message."""
    body = {
        "message_id": "m1",
        "from": "+919876543210",
        "to": "+14155550100",
        "ts": "2025-01-15T10:00:00Z",
        "text": "Hello"
    }
    
    body_str = json.dumps(body)
    signature = compute_signature(body_str, WEBHOOK_SECRET)
    
    response = requests.post(
        f"{BASE_URL}/webhook",
        data=body_str,
        headers={
            "Content-Type": "application/json",
            "X-Signature": signature
        }
    )
    
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_webhook_duplicate():
    """Test webhook idempotency - duplicate message_id returns 200."""
    body = {
        "message_id": "m1",
        "from": "+919876543210",
        "to": "+14155550100",
        "ts": "2025-01-15T10:00:00Z",
        "text": "Hello"
    }
    
    body_str = json.dumps(body)
    signature = compute_signature(body_str, WEBHOOK_SECRET)
    
    # First request
    response1 = requests.post(
        f"{BASE_URL}/webhook",
        data=body_str,
        headers={
            "Content-Type": "application/json",
            "X-Signature": signature
        }
    )
    
    # Duplicate request
    response2 = requests.post(
        f"{BASE_URL}/webhook",
        data=body_str,
        headers={
            "Content-Type": "application/json",
            "X-Signature": signature
        }
    )
    
    assert response1.status_code == 200
    assert response2.status_code == 200
    assert response1.json()["status"] == "ok"
    assert response2.json()["status"] == "ok"


def test_webhook_validation_error():
    """Test webhook with invalid payload returns 422."""
    body = {
        "message_id": "",
        "from": "invalid",
        "to": "+14155550100",
        "ts": "invalid-timestamp",
        "text": "Hello"
    }
    
    body_str = json.dumps(body)
    signature = compute_signature(body_str, WEBHOOK_SECRET)
    
    response = requests.post(
        f"{BASE_URL}/webhook",
        data=body_str,
        headers={
            "Content-Type": "application/json",
            "X-Signature": signature
        }
    )
    
    assert response.status_code == 422

