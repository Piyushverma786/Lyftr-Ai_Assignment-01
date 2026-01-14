"""Database operations for messages."""
import sqlite3
from datetime import datetime
from typing import List, Optional, Dict, Any
from app.config import settings


def insert_message(
    message_id: str,
    from_msisdn: str,
    to_msisdn: str,
    ts: str,
    text: Optional[str],
) -> Dict[str, str]:
    """
    Insert a message into the database.
    Returns {"status": "created"} or {"status": "duplicate"}.
    """
    created_at = datetime.utcnow().isoformat() + "Z"
    
    if settings.DATABASE_URL.startswith("sqlite:///"):
        db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    else:
        db_path = settings.DATABASE_URL
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO messages (message_id, from_msisdn, to_msisdn, ts, text, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (message_id, from_msisdn, to_msisdn, ts, text, created_at))
        conn.commit()
        result = {"status": "created"}
    except sqlite3.IntegrityError:
        # message_id already exists
        result = {"status": "duplicate"}
    finally:
        conn.close()
    
    return result


def get_messages(
    limit: int = 50,
    offset: int = 0,
    from_msisdn: Optional[str] = None,
    since: Optional[str] = None,
    q: Optional[str] = None,
) -> tuple[List[Dict[str, Any]], int]:
    """
    Retrieve messages with pagination and filters.
    Returns (messages_list, total_count).
    """
    if settings.DATABASE_URL.startswith("sqlite:///"):
        db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    else:
        db_path = settings.DATABASE_URL
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Build WHERE clause
    conditions = []
    params = []
    
    if from_msisdn:
        conditions.append("from_msisdn = ?")
        params.append(from_msisdn)
    
    if since:
        conditions.append("ts >= ?")
        params.append(since)
    
    if q:
        conditions.append("text LIKE ?")
        params.append(f"%{q}%")
    
    where_clause = " AND ".join(conditions) if conditions else "1=1"
    
    # Get total count
    count_query = f"SELECT COUNT(*) FROM messages WHERE {where_clause}"
    cursor.execute(count_query, params)
    total = cursor.fetchone()[0]
    
    # Get paginated results
    query = f"""
        SELECT message_id, from_msisdn, to_msisdn, ts, text
        FROM messages
        WHERE {where_clause}
        ORDER BY ts ASC, message_id ASC
        LIMIT ? OFFSET ?
    """
    params.extend([limit, offset])
    cursor.execute(query, params)
    
    rows = cursor.fetchall()
    messages = [
        {
            "message_id": row["message_id"],
            "from": row["from_msisdn"],
            "to": row["to_msisdn"],
            "ts": row["ts"],
            "text": row["text"],
        }
        for row in rows
    ]
    
    conn.close()
    return messages, total


def get_stats() -> Dict[str, Any]:
    """Get message statistics."""
    if settings.DATABASE_URL.startswith("sqlite:///"):
        db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    else:
        db_path = settings.DATABASE_URL
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Total messages
    cursor.execute("SELECT COUNT(*) FROM messages")
    total_messages = cursor.fetchone()[0]
    
    # Unique senders count
    cursor.execute("SELECT COUNT(DISTINCT from_msisdn) FROM messages")
    senders_count = cursor.fetchone()[0]
    
    # Messages per sender (top 10)
    cursor.execute("""
        SELECT from_msisdn, COUNT(*) as count
        FROM messages
        GROUP BY from_msisdn
        ORDER BY count DESC
        LIMIT 10
    """)
    rows = cursor.fetchall()
    messages_per_sender = [
        {"from": row["from_msisdn"], "count": row["count"]}
        for row in rows
    ]
    
    # First and last message timestamps
    cursor.execute("SELECT MIN(ts) as first_ts, MAX(ts) as last_ts FROM messages")
    row = cursor.fetchone()
    first_message_ts = row["first_ts"] if row["first_ts"] else None
    last_message_ts = row["last_ts"] if row["last_ts"] else None
    
    conn.close()
    
    return {
        "total_messages": total_messages,
        "senders_count": senders_count,
        "messages_per_sender": messages_per_sender,
        "first_message_ts": first_message_ts,
        "last_message_ts": last_message_ts,
    }

