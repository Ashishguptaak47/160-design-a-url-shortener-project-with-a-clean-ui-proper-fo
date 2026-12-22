import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

DB_PATH = os.environ.get("DATABASE_PATH", "urls.db")

def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn

def init_db(db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                clicks INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                last_accessed TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS clicks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url_id INTEGER NOT NULL REFERENCES urls(id) ON DELETE CASCADE,
                clicked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                referrer TEXT,
                user_agent TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_urls_code ON urls(code);
            CREATE INDEX IF NOT EXISTS idx_clicks_url_id ON clicks(url_id);
            """
        )

class URLRepository:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        init_db(self.db_path)

    def create_url(self, code: str, original_url: str) -> Optional[Dict[str, Any]]:
        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO urls (code, original_url) VALUES (?, ?)",
                    (code, original_url),
                )
                url_id = cursor.lastrowid
                return self.get_by_id(url_id)
        except sqlite3.IntegrityError:
            return None

    def get_by_code(self, code: str) -> Optional[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM urls WHERE code = ?", (code,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_by_id(self, url_id: int) -> Optional[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM urls WHERE id = ?", (url_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def list_all(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM urls ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
            return [dict(row) for row in cursor.fetchall()]

    def record_click(self, code: str, referrer: Optional[str] = None, user_agent: Optional[str] = None) -> Optional[str]:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, original_url FROM urls WHERE code = ?", (code,))
            row = cursor.fetchone()
            if not row:
                return None
            url_id = row["id"]
            original_url = row["original_url"]
            now = datetime.utcnow().isoformat()

            cursor.execute(
                "UPDATE urls SET clicks = clicks + 1, last_accessed = ? WHERE id = ?",
                (now, url_id),
            )
            cursor.execute(
                "INSERT INTO clicks (url_id, referrer, user_agent) VALUES (?, ?, ?)",
                (url_id, referrer or "Direct", user_agent or "Unknown"),
            )
            return original_url

    def get_clicks_for_url(self, code: str, limit: int = 20) -> List[Dict[str, Any]]:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT c.id, c.clicked_at, c.referrer, c.user_agent
                FROM clicks c
                JOIN urls u ON u.id = c.url_id
                WHERE u.code = ?
                ORDER BY c.clicked_at DESC
                LIMIT ?
                """,
                (code, limit),
            )
            return [dict(row) for row in cursor.fetchall()]

    def delete_by_code(self, code: str) -> bool:
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM urls WHERE code = ?", (code,))
            return cursor.rowcount > 0
