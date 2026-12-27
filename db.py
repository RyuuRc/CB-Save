import hashlib
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "history.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ClipboardDB:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS clips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                content_hash TEXT NOT NULL UNIQUE,
                tag TEXT NOT NULL DEFAULT 'text',
                is_pinned INTEGER NOT NULL DEFAULT 0,
                is_sensitive INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_clips_created_at ON clips(created_at DESC)"
        )
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_clips_tag ON clips(tag)"
        )
        self.conn.commit()

    def add_clip(self, content: str, tag: str, is_sensitive: bool) -> None:
        cleaned = content
        if not cleaned.strip():
            return

        content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
        now = _utc_now()

        # Deduplicate: if already stored, bump timestamp to move it back to top
        self.conn.execute(
            """
            INSERT INTO clips (content, content_hash, tag, is_pinned, is_sensitive, created_at)
            VALUES (?, ?, ?, 0, ?, ?)
            ON CONFLICT(content_hash) DO UPDATE SET
                created_at = excluded.created_at,
                tag = excluded.tag,
                is_sensitive = excluded.is_sensitive
            """,
            (cleaned, content_hash, tag, int(is_sensitive), now),
        )
        self.conn.commit()

    def search(self, query: str = "", tag_filter: str = "all", limit: int = 100) -> list[sqlite3.Row]:
        sql = "SELECT * FROM clips WHERE 1=1"
        params: list[object] = []

        if tag_filter == "pinned":
            sql += " AND is_pinned = 1"
        elif tag_filter != "all":
            sql += " AND tag = ?"
            params.append(tag_filter)

        if query.strip():
            sql += " AND content LIKE ?"
            params.append(f"%{query.strip()}%")

        sql += " ORDER BY is_pinned DESC, created_at DESC LIMIT ?"
        params.append(limit)

        return self.conn.execute(sql, params).fetchall()

    def toggle_pin(self, clip_id: int) -> None:
        self.conn.execute(
            "UPDATE clips SET is_pinned = CASE WHEN is_pinned = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (clip_id,),
        )
        self.conn.commit()

    def delete_clip(self, clip_id: int) -> None:
        self.conn.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
        self.conn.commit()

    def clear_expired_sensitive(self, minutes: int = 10) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
        self.conn.execute(
            "DELETE FROM clips WHERE is_sensitive = 1 AND is_pinned = 0 AND created_at < ?",
            (cutoff,),
        )
        self.conn.commit()

    def clear_old_unpinned(self, days: int = 30) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        self.conn.execute(
            "DELETE FROM clips WHERE is_pinned = 0 AND created_at < ?",
            (cutoff,),
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()