"""Couche de persistance compatible PythonAnywhere (SQLite WAL + MySQL optionnel)."""

from __future__ import annotations

import json
import os
import random
import sqlite3
import time
from typing import Callable

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("BANKROLL_DB_PATH"):
    DEFAULT_DB_PATH = os.environ["BANKROLL_DB_PATH"]
elif os.environ.get("RENDER"):
    DEFAULT_DB_PATH = "/tmp/bankroll.db"
else:
    DEFAULT_DB_PATH = os.path.join(BASE_DIR, "data", "bankroll.db")


class RoomConflictError(Exception):
    """Conflit de version optimiste lors d'une écriture concurrente."""


class RoomNotFoundError(Exception):
    """Salle introuvable."""


def _use_mysql() -> bool:
    return bool(os.environ.get("MYSQL_HOST") or os.environ.get("DATABASE_URL", "").startswith("mysql"))


def _get_mysql_connection():
    import pymysql
    from urllib.parse import urlparse

    url = os.environ.get("DATABASE_URL", "")
    if url.startswith("mysql"):
        parsed = urlparse(url)
        return pymysql.connect(
            host=parsed.hostname or "localhost",
            port=parsed.port or 3306,
            user=parsed.username or "root",
            password=parsed.password or "",
            database=(parsed.path or "/bankroll").lstrip("/"),
            charset="utf8mb4",
            autocommit=False,
        )
    return pymysql.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "bankroll"),
        charset="utf8mb4",
        autocommit=False,
    )


def _get_sqlite_connection(db_path: str | None = None) -> sqlite3.Connection:
    path = db_path or DEFAULT_DB_PATH
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15.0, isolation_level="DEFERRED")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=15000")
    return conn


class RoomStorage:
    """Persistance des salles de jeu avec verrouillage optimiste."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or DEFAULT_DB_PATH
        self.mysql = _use_mysql() and db_path is None
        self._init_schema()

    def _connect(self):
        if self.mysql:
            return _get_mysql_connection()
        return _get_sqlite_connection(self.db_path)

    def _ph(self) -> str:
        return "%s" if self.mysql else "?"

    def _init_schema(self) -> None:
        conn = self._connect()
        try:
            cur = conn.cursor()
            if self.mysql:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS rooms (
                        code VARCHAR(12) PRIMARY KEY,
                        status VARCHAR(16) NOT NULL,
                        version INT NOT NULL,
                        updated_at DOUBLE NOT NULL,
                        state_json LONGTEXT NOT NULL
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """
                )
            else:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS rooms (
                        code TEXT PRIMARY KEY,
                        status TEXT NOT NULL,
                        version INTEGER NOT NULL,
                        updated_at REAL NOT NULL,
                        state_json TEXT NOT NULL
                    )
                    """
                )
            conn.commit()
        finally:
            conn.close()

    def create_room(self, code: str, state: dict) -> dict:
        now = time.time()
        state["version"] = 1
        state["updated_at"] = now
        payload = json.dumps(state, separators=(",", ":"), ensure_ascii=False)
        ph = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"INSERT INTO rooms (code, status, version, updated_at, state_json) VALUES ({ph},{ph},{ph},{ph},{ph})",
                (code, state["status"], 1, now, payload),
            )
            conn.commit()
            return state
        finally:
            conn.close()

    def get_room_raw(self, code: str) -> tuple[int, dict] | None:
        ph = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(f"SELECT version, state_json FROM rooms WHERE code = {ph}", (code,))
            row = cur.fetchone()
            if not row:
                return None
            version = int(row[0])
            state = json.loads(row[1])
            state["version"] = version
            return version, state
        finally:
            conn.close()

    def get_room_version(self, code: str) -> int | None:
        ph = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(f"SELECT version FROM rooms WHERE code = {ph}", (code,))
            row = cur.fetchone()
            return int(row[0]) if row else None
        finally:
            conn.close()

    def save_room_if_version(self, code: str, expected_version: int, state: dict) -> dict:
        now = time.time()
        next_version = expected_version + 1
        state["version"] = next_version
        state["updated_at"] = now
        payload = json.dumps(state, separators=(",", ":"), ensure_ascii=False)
        ph = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"""
                UPDATE rooms
                SET status = {ph}, version = {ph}, updated_at = {ph}, state_json = {ph}
                WHERE code = {ph} AND version = {ph}
                """,
                (state["status"], next_version, now, payload, code, expected_version),
            )
            if cur.rowcount == 0:
                conn.rollback()
                raise RoomConflictError(f"Conflit de version sur la salle {code}")
            conn.commit()
            return state
        finally:
            conn.close()

    def mutate_room(self, code: str, mutator: Callable[[dict], tuple[dict, object]], retries: int = 8):
        """Charge une salle, applique mutator(state) -> (new_state, result) et sauvegarde atomiquement."""
        for attempt in range(retries):
            loaded = self.get_room_raw(code)
            if loaded is None:
                raise RoomNotFoundError("Salle introuvable.")
            expected_version, state = loaded
            new_state, result = mutator(state)
            try:
                saved = self.save_room_if_version(code, expected_version, new_state)
                return saved, result
            except RoomConflictError:
                if attempt == retries - 1:
                    raise
                time.sleep(0.015 * (attempt + 1) + random.uniform(0, 0.015))
        raise RoomConflictError("Trop de requêtes concurrentes, veuillez réessayer.")

    def list_public_rooms(self, limit: int = 20) -> list[dict]:
        """Retourne les salles en attente actives des 2 dernières heures."""
        cutoff_cleanup = time.time() - 86400
        cutoff_lobby = time.time() - 7200
        ph = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(f"DELETE FROM rooms WHERE updated_at < {ph}", (cutoff_cleanup,))
            conn.commit()
            cur.execute(
                f"""
                SELECT code, version, updated_at, state_json
                FROM rooms
                WHERE status = 'lobby' AND updated_at >= {ph}
                ORDER BY updated_at DESC
                LIMIT {ph}
                """,
                (cutoff_lobby, int(limit)),
            )
            rows = cur.fetchall()
            out = []
            for code, version, updated_at, state_json in rows:
                try:
                    st = json.loads(state_json)
                    rules = st.get("rules", {})
                    players = st.get("players", [])
                    out.append(
                        {
                            "code": code,
                            "version": int(version),
                            "updated_at": float(updated_at),
                            "mode": rules.get("mode", "classic"),
                            "player_count": len(players),
                            "max_players": int(rules.get("max_players", 6)),
                            "host_name": players[0]["name"] if players else "Hôte",
                        }
                    )
                except Exception:
                    continue
            return out
        finally:
            conn.close()
