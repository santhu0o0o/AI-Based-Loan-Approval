"""SQLite-backed store of past predictions (``instance/loanwise.db`` by default).

Every row belongs to one owner (an anonymous per-browser token issued by the
API, see :mod:`loanwise.api.owner`). All reads, lookups and deletes are scoped
to an owner, so one visitor can never see or remove another visitor's checks.
Rows saved before ownership existed have no owner and are visible to nobody.

Each call opens its own short-lived connection, so one repository instance can
be shared safely across request threads; writes are additionally serialised
with a lock to avoid ``database is locked`` errors under the dev server.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypedDict

_SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT    NOT NULL,
    inputs      TEXT    NOT NULL,
    approved    INTEGER NOT NULL,
    verdict     TEXT    NOT NULL,
    confidence  REAL    NOT NULL,
    result      TEXT,
    owner_id    TEXT
)
"""
_INDEX = "CREATE INDEX IF NOT EXISTS idx_predictions_owner ON predictions (owner_id, id)"
_INSERT = (
    "INSERT INTO predictions (created_at, inputs, approved, verdict, confidence, result, owner_id) "
    "VALUES (?, ?, ?, ?, ?, ?, ?)"
)
_SELECT_RECENT = (
    "SELECT id, created_at, inputs, approved, verdict, confidence "
    "FROM predictions WHERE owner_id = ? ORDER BY id DESC LIMIT ?"
)
_SELECT_ONE = (
    "SELECT id, created_at, inputs, approved, verdict, confidence, result "
    "FROM predictions WHERE id = ? AND owner_id = ?"
)
_DELETE_OWNED = "DELETE FROM predictions WHERE owner_id = ?"
_CONNECT_TIMEOUT_SECONDS = 10


class HistoryItem(TypedDict):
    """One row of ``GET /api/history``."""

    id: int
    created_at: str
    inputs: dict[str, Any]
    approved: bool
    verdict: str
    confidence: float


class HistoryRepository:
    """Append-only prediction log with list and clear operations."""

    def __init__(self, path: Path) -> None:
        """Create the database file (and its directory) if needed."""
        self.path = path
        self._write_lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(_SCHEMA)
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(predictions)")}
            if "owner_id" not in columns:  # databases created before ownership existed
                conn.execute("ALTER TABLE predictions ADD COLUMN owner_id TEXT")
            conn.execute(_INDEX)

    def add(
        self,
        inputs: Mapping[str, Any],
        *,
        approved: bool,
        verdict: str,
        confidence: float,
        result: Mapping[str, Any] | None = None,
        owner_id: str,
    ) -> int:
        """Store one prediction for ``owner_id`` and return its new id."""
        if not owner_id:
            raise ValueError("owner_id is required")
        created = datetime.now(timezone.utc).isoformat(timespec="seconds")
        row = (
            created,
            json.dumps(dict(inputs), ensure_ascii=False),
            int(bool(approved)),
            verdict,
            float(confidence),
            json.dumps(dict(result), ensure_ascii=False) if result else None,
            owner_id,
        )
        with self._write_lock, self._connect() as conn:
            cursor = conn.execute(_INSERT, row)
            return int(cursor.lastrowid or 0)

    def get(self, prediction_id: int, *, owner_id: str) -> dict[str, Any] | None:
        """Fetch one prediction by ID, or None if it does not exist or belongs to someone else."""
        if not owner_id:
            return None
        with self._connect() as conn:
            row = conn.execute(_SELECT_ONE, (int(prediction_id), owner_id)).fetchone()
        if not row:
            return None
        res_data = json.loads(row["result"]) if row["result"] else {}
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "inputs": json.loads(row["inputs"]),
            "approved": bool(row["approved"]),
            "verdict": row["verdict"],
            "confidence": row["confidence"],
            "result": res_data,
        }

    def list_recent(self, *, owner_id: str, limit: int = 50) -> list[HistoryItem]:
        """Return up to ``limit`` of ``owner_id``'s predictions, newest first."""
        if not owner_id:
            return []
        with self._connect() as conn:
            rows = conn.execute(_SELECT_RECENT, (owner_id, int(limit))).fetchall()
        return [
            HistoryItem(
                id=row["id"],
                created_at=row["created_at"],
                inputs=json.loads(row["inputs"]),
                approved=bool(row["approved"]),
                verdict=row["verdict"],
                confidence=row["confidence"],
            )
            for row in rows
        ]

    def clear(self, *, owner_id: str) -> None:
        """Delete every prediction that belongs to ``owner_id`` (nobody else's)."""
        if not owner_id:
            return
        with self._write_lock, self._connect() as conn:
            conn.execute(_DELETE_OWNED, (owner_id,))

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection that commits on success and always closes."""
        conn = sqlite3.connect(self.path, timeout=_CONNECT_TIMEOUT_SECONDS)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()
