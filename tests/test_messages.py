"""Tests for /messages endpoint."""
import hmac
import hashlib
import json
import pytest
import requests


BASE_URL = "http://localhost:8000"
WEBHOOK_SECRET = "testsecret"


def compute_signature(body: str, secret: str) -> str:
    """Compute HMAC-SHA256 signature."""
    return hmac.new(
        secret.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()


def send_message(message_id: str, from_num: str, to_num: str, ts: str, text: str = "Test"):
    """Helper to send a webhook message."""
    body = {
        "message_id": message_id,
        "from": from_num,
        "to": to_num,
        "ts": ts,
        "text": text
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
    
    return response


def test_messages_basic_listing():
    """Test basic message listing."""
    # Send a few messages
    send_message("msg1", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "First")
    send_message("msg2", "+911234567890", "+14155550100", "2025-01-15T11:00:00Z", "Second")
    
    response = requests.get(f"{BASE_URL}/messages")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    assert data["limit"] == 50
    assert data["offset"] == 0


def test_messages_pagination():
    """Test message pagination."""
    # Send multiple messages
    for i in range(5):
        send_message(f"pag{i}", "+919876543210", "+14155550100", f"2025-01-15T{10+i}:00:00Z", f"Message {i}")
    
    # Get first page
    response1 = requests.get(f"{BASE_URL}/messages?limit=2&offset=0")
    assert response1.status_code == 200
    data1 = response1.json()
    assert len(data1["data"]) == 2
    assert data1["limit"] == 2
    assert data1["offset"] == 0
    
    # Get second page
    response2 = requests.get(f"{BASE_URL}/messages?limit=2&offset=2")
    assert response2.status_code == 200
    data2 = response2.json()
    assert len(data2["data"]) == 2
    assert data2["limit"] == 2
    assert data2["offset"] == 2


def test_messages_filter_by_from():
    """Test filtering messages by from number."""
    send_message("f1", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "From sender1")
    send_message("f2", "+911234567890", "+14155550100", "2025-01-15T11:00:00Z", "From sender2")
    
    response = requests.get(f"{BASE_URL}/messages?from=+919876543210")
    
    assert response.status_code == 200
    data = response.json()
    assert all(msg["from"] == "+919876543210" for msg in data["data"])


def test_messages_filter_by_since():
    """Test filtering messages by timestamp."""
    send_message("s1", "+919876543210", "+14155550100", "2025-01-15T09:00:00Z", "Early")
    send_message("s2", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "Late")
    
    response = requests.get(f"{BASE_URL}/messages?since=2025-01-15T09:30:00Z")
    
    assert response.status_code == 200
    data = response.json()
    assert all(msg["ts"] >= "2025-01-15T09:30:00Z" for msg in data["data"])


def test_messages_filter_by_q():
    """Test text search filter."""
    send_message("q1", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "Hello World")
    send_message("q2", "+919876543210", "+14155550100", "2025-01-15T11:00:00Z", "Goodbye")
    
    response = requests.get(f"{BASE_URL}/messages?q=Hello")
    
    assert response.status_code == 200
    data = response.json()
    assert all("Hello" in msg.get("text", "").lower() for msg in data["data"])


def test_messages_ordering():
    """Test that messages are ordered by ts ASC, message_id ASC."""
    send_message("o3", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "Third")
    send_message("o1", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "First")
    send_message("o2", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "Second")
    
    response = requests.get(f"{BASE_URL}/messages")
    
    assert response.status_code == 200
    data = response.json()
    messages = data["data"]
    
    # Check ordering: ts ASC, then message_id ASC
    for i in range(len(messages) - 1):
        curr = messages[i]
        next_msg = messages[i + 1]
        assert curr["ts"] <= next_msg["ts"]
        if curr["ts"] == next_msg["ts"]:
            assert curr["message_id"] <= next_msg["message_id"]

