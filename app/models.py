"""Database models and schema initialization."""
import sqlite3
from datetime import datetime
from typing import Optional
from pathlib import Path


def init_db(database_url: str) -> None:
    """Initialize the database schema."""
    # Extract path from sqlite:/// URL
    if database_url.startswith("sqlite:///"):
        db_path = database_url.replace("sqlite:///", "")
    else:
        db_path = database_url
    
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            message_id TEXT PRIMARY KEY,
            from_msisdn TEXT NOT NULL,
            to_msisdn TEXT NOT NULL,
            ts TEXT NOT NULL,
            text TEXT,
            created_at TEXT NOT NULL
        )
    """)
    
    # Create index for filtering
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_from_msisdn ON messages(from_msisdn)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_ts ON messages(ts)
    """)
    
    conn.commit()
    conn.close()


def check_db_connection(database_url: str) -> bool:
    """Check if database is accessible."""
    try:
        if database_url.startswith("sqlite:///"):
            db_path = database_url.replace("sqlite:///", "")
        else:
            db_path = database_url
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        conn.close()
        return True
    except Exception:
        return False

