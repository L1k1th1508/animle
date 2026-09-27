import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from engine.target_selection import pick_daily_target

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "animle.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

def get_connection(db_path: Optional[Path | str] = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Optional[Path | str] = None) -> None:
    """Initialize SQLite database using schema.sql."""
    conn = get_connection(db_path)
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema_sql = f.read()
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()

def ensure_db_ready(db_path: Optional[Path | str] = None) -> None:
    """Safely ensure required tables exist before querying."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='daily_target'")
        if not cursor.fetchone():
            with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
                schema_sql = f.read()
            conn.executescript(schema_sql)
            conn.commit()
    finally:
        conn.close()

def get_recent_history(anime_id: str, window: Optional[int] = None, db_path: Optional[Path | str] = None) -> List[str]:
    """
    Get recent target character IDs for a given anime_id, ordered chronologically.
    If window is specified, returns at most `window` most recent.
    """
    ensure_db_ready(db_path)
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        if window is not None:
            query = """
                SELECT character_id FROM daily_target
                WHERE anime_id = ?
                ORDER BY date DESC
                LIMIT ?
            """
            cursor.execute(query, (anime_id, window))
            rows = cursor.fetchall()
            return [row["character_id"] for row in reversed(rows)]
        else:
            query = """
                SELECT character_id FROM daily_target
                WHERE anime_id = ?
                ORDER BY date ASC
            """
            cursor.execute(query, (anime_id,))
            rows = cursor.fetchall()
            return [row["character_id"] for row in rows]
    finally:
        conn.close()

def get_or_create_daily_target(
    anime_id: str,
    all_characters: List[Dict[str, Any]],
    target_date: Optional[str] = None,
    db_path: Optional[Path | str] = None
) -> str:
    """
    Retrieve the character_id for the daily target of `anime_id` on `target_date`.
    If not already generated, deterministically picks one using `target_selection`,
    considering recent history from the store, and persists it.
    """
    if target_date is None:
        target_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    ensure_db_ready(db_path)
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT character_id FROM daily_target WHERE anime_id = ? AND date = ?",
            (anime_id, target_date)
        )
        row = cursor.fetchone()
        if row:
            return row["character_id"]

        # If not present, query recent history and pick
        recent_history = get_recent_history(anime_id, window=10, db_path=db_path)
        chosen = pick_daily_target(
            anime_id=anime_id,
            all_characters=all_characters,
            history_store=recent_history,
            target_date=target_date
        )
        chosen_id = chosen["id"]

        cursor.execute(
            "INSERT OR IGNORE INTO daily_target (anime_id, date, character_id) VALUES (?, ?, ?)",
            (anime_id, target_date, chosen_id)
        )
        conn.commit()
        return chosen_id
    finally:
        conn.close()

def record_guess(
    anime_id: str,
    date_str: str,
    session_id: str,
    character_id: str,
    db_path: Optional[Path | str] = None
) -> None:
    """Record a guess submission in guess_history."""
    ensure_db_ready(db_path)
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        now_ts = datetime.now(timezone.utc).isoformat()
        cursor.execute(
            """
            INSERT INTO guess_history (anime_id, date, session_id, character_id, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (anime_id, date_str, session_id, character_id, now_ts)
        )
        conn.commit()
    finally:
        conn.close()

def get_session_guesses(
    anime_id: str,
    date_str: str,
    session_id: str,
    db_path: Optional[Path | str] = None
) -> List[str]:
    """Retrieve all character IDs guessed by this session for this anime and date."""
    ensure_db_ready(db_path)
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT character_id FROM guess_history
            WHERE anime_id = ? AND date = ? AND session_id = ?
            ORDER BY id ASC
            """,
            (anime_id, date_str, session_id)
        )
        rows = cursor.fetchall()
        return [row["character_id"] for row in rows]
    finally:
        conn.close()
