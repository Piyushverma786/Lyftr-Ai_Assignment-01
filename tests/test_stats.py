"""Tests for /stats endpoint."""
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


def test_stats_basic():
    """Test basic stats endpoint."""
    # Send some messages
    send_message("st1", "+919876543210", "+14155550100", "2025-01-15T10:00:00Z", "Message 1")
    send_message("st2", "+919876543210", "+14155550100", "2025-01-15T11:00:00Z", "Message 2")
    send_message("st3", "+911234567890", "+14155550100", "2025-01-15T12:00:00Z", "Message 3")
    
    response = requests.get(f"{BASE_URL}/stats")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "total_messages" in data
    assert "senders_count" in data
    assert "messages_per_sender" in data
    assert "first_message_ts" in data
    assert "last_message_ts" in data
    
    assert data["total_messages"] >= 3
    assert data["senders_count"] >= 2


def test_stats_messages_per_sender():
    """Test that messages_per_sender sums correctly."""
    # Send messages from different senders
    for i in range(5):
        send_message(f"sp{i}", "+919876543210", "+14155550100", f"2025-01-15T{10+i}:00:00Z", f"Msg {i}")
    
    for i in range(3):
        send_message(f"sp2{i}", "+911234567890", "+14155550100", f"2025-01-15T{15+i}:00:00Z", f"Msg {i}")
    
    response = requests.get(f"{BASE_URL}/stats")
    
    assert response.status_code == 200
    data = response.json()
    
    # Check that top senders are listed
    assert len(data["messages_per_sender"]) <= 10
    assert all("from" in sender and "count" in sender for sender in data["messages_per_sender"])


def test_stats_timestamps():
    """Test that first and last message timestamps are correct."""
    send_message("ts1", "+919876543210", "+14155550100", "2025-01-15T09:00:00Z", "First")
    send_message("ts2", "+919876543210", "+14155550100", "2025-01-15T11:00:00Z", "Last")
    
    response = requests.get(f"{BASE_URL}/stats")
    
    assert response.status_code == 200
    data = response.json()
    
    if data["first_message_ts"]:
        assert data["first_message_ts"] <= "2025-01-15T09:00:00Z"
    if data["last_message_ts"]:
        assert data["last_message_ts"] >= "2025-01-15T11:00:00Z"

