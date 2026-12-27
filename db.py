import sqlite3
import time
from pathlib import Path
from typing import Optional

from paths import DB_PATH

SECRET_TTL_SECONDS = 600   # 10 minutes
MAX_UNPINNED_CLIPS = 1000
PRUNE_EVERY_INSERTS = 25


class ClipboardDB:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self._insert_count = 0
        self.conn = sqlite3.connect(self.db_path, timeout=5.0)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA busy_timeout=5000;")
        self._init_schema()
        self.purge_expired_secrets()
        self.prune_old_unpinned()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL UNIQUE,
                tag TEXT NOT NULL DEFAULT 'Text',
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                expires_at REAL
            );
            CREATE INDEX IF NOT EXISTS idx_clips_sort
                ON clips (pinned DESC, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_clips_tag
                ON clips (tag);
            """
        )
        self.conn.commit()

    def add_clip(self, content: str, tag: str) -> None:
        now = time.time()
        expires_at = now + SECRET_TTL_SECONDS if tag == "Secret" else None

        self.conn.execute(
            """
            INSERT INTO clips (content, tag, pinned, created_at, updated_at, expires_at)
            VALUES (?, ?, 0, ?, ?, ?)
            ON CONFLICT(content) DO UPDATE SET
                tag = excluded.tag,
                updated_at = excluded.updated_at,
                expires_at = excluded.expires_at
            """,
            (content, tag, now, now, expires_at),
        )
        self.conn.commit()

        # Batch pruning instead of running it on every copy
        self._insert_count += 1
        if self._insert_count >= PRUNE_EVERY_INSERTS:
            self._insert_count = 0
            self.prune_old_unpinned()

    def get_clips(
        self, search: str = "", tag_filter: str = "All"
    ) -> list[sqlite3.Row]:
        now = time.time()
        # Filter expired secrets cheaply without doing a DELETE write on every read
        clauses = ["(expires_at IS NULL OR expires_at > ?)"]
        params: list = [now]

        if tag_filter == "Pinned":
            clauses.append("pinned = 1")
        elif tag_filter != "All":
            clauses.append("tag = ?")
            params.append(tag_filter)

        if search:
            clauses.append("content LIKE ?")
            params.append(f"%{search}%")

        where = f"WHERE {' AND '.join(clauses)}"
        query = f"""
            SELECT id, substr(content, 1, 200) AS snippet, tag, pinned, expires_at
            FROM clips
            {where}
            ORDER BY pinned DESC, updated_at DESC
            LIMIT 200
        """
        return list(self.conn.execute(query, params).fetchall())

    def toggle_pin(self, clip_id: int) -> None:
        self.conn.execute(
            "UPDATE clips SET pinned = CASE WHEN pinned = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (clip_id,),
        )
        self.conn.commit()

    def delete_clip(self, clip_id: int, force_pinned: bool = False) -> bool:
        if not force_pinned:
            row = self.conn.execute(
                "SELECT pinned FROM clips WHERE id = ?", (clip_id,)
            ).fetchone()
            if row and row["pinned"]:
                return False
        self.conn.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
        self.conn.commit()
        return True

    def clear_unpinned(self) -> int:
        cur = self.conn.execute("DELETE FROM clips WHERE pinned = 0")
        self.conn.commit()
        return cur.rowcount

    def purge_expired_secrets(self) -> int:
        now = time.time()
        cur = self.conn.execute(
            "DELETE FROM clips WHERE expires_at IS NOT NULL AND expires_at <= ?",
            (now,),
        )
        self.conn.commit()
        return cur.rowcount

    def prune_old_unpinned(self, limit: int = MAX_UNPINNED_CLIPS) -> None:
        self.conn.execute(
            """
            DELETE FROM clips
            WHERE pinned = 0
              AND id NOT IN (
                  SELECT id FROM clips
                  WHERE pinned = 0
                  ORDER BY updated_at DESC
                  LIMIT ?
              )
            """,
            (limit,),
        )
        self.conn.commit()

    def get_content(self, clip_id: int) -> Optional[tuple[str, str]]:
        row = self.conn.execute(
            "SELECT content, tag FROM clips WHERE id = ?", (clip_id,)
        ).fetchone()
        if not row:
            return None
        return row["content"], row["tag"]

    def close(self) -> None:
        self.conn.close()