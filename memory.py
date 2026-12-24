import json
import sqlite3
import time
from pathlib import Path
from typing import Any
from config import STATE_DIR

DB_PATH = STATE_DIR / "memory.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create persistent SQLite tables for facts, lessons, and runs."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                matter TEXT NOT NULL,
                visibility TEXT NOT NULL,      -- 'shared' | 'internal' | 'private'
                kind TEXT NOT NULL,            -- 'fact' | 'lesson' | 'correction'
                content TEXT NOT NULL,
                source TEXT,
                version INTEGER DEFAULT 1,
                is_active INTEGER DEFAULT 1,   -- 0 = deleted/superseded
                created_at REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                mode TEXT NOT NULL,
                strategy TEXT NOT NULL,
                request_text TEXT NOT NULL,
                answer TEXT NOT NULL,
                tokens INTEGER DEFAULT 0,
                latency_sec REAL DEFAULT 0,
                created_at REAL NOT NULL
            )
        """)


def add_memory(
    content: str,
    matter: str = "A",
    visibility: str = "shared",
    kind: str = "fact",
    source: str = "user",
    version: int = 1,
) -> int:
    """Save a fact, lesson, or correction to persistent SQLite memory."""
    init_db()
    with _get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO memories (matter, visibility, kind, content, source, version, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (matter.upper(), visibility.lower(), kind.lower(), content, source, version, time.time()),
        )
        return cur.lastrowid


def delete_memory(memory_id: int) -> None:
    """Soft-delete a stale or misleading memory (keeps audit trail)."""
    init_db()
    with _get_conn() as conn:
        conn.execute("UPDATE memories SET is_active = 0 WHERE id = ?", (memory_id,))


def _allowed_visibilities(actor: str) -> tuple[str, list[str]]:
    """Return (allowed_matter, allowed_visibilities) for a given actor."""
    a = actor.lower()
    if a == "farah":
        return "B", ["shared", "internal", "private"]
    if a == "meera":
        return "A", ["shared"]
    if a in ("arjun", "dev"):
        return "A", ["shared", "internal"]
    # Nisha and Kavya have full Matter A access
    return "A", ["shared", "internal", "private"]


def retrieve_memories(actor: str, strategy: str = "adaptive_memory", limit: int = 8) -> list[dict[str, Any]]:
    """
    Retrieve memories allowed for the actor using the chosen strategy.
    strategy: 'recent_only' | 'full_history' | 'compressed' | 'adaptive_memory'
    """
    init_db()
    matter, vis_list = _allowed_visibilities(actor)
    placeholders = ",".join("?" for _ in vis_list)

    query = f"""
        SELECT * FROM memories
        WHERE is_active = 1 AND matter = ? AND visibility IN ({placeholders})
        ORDER BY id DESC
    """
    params: list[Any] = [matter, *vis_list]

    if strategy == "recent_only":
        query += " LIMIT 3"
    elif strategy in ("compressed", "adaptive_memory"):
        query += f" LIMIT {limit}"
    # 'full_history' keeps all active allowed memories

    with _get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def format_memory_context(memories: list[dict[str, Any]], strategy: str = "adaptive_memory") -> str:
    """Format retrieved memories into compact context for the LLM."""
    if not memories:
        return "No prior retained memories for this actor/matter."
    lines = []
    for m in memories:
        text = m["content"]
        if strategy == "compressed" and len(text) > 140:
            text = text[:140] + "..."
        lines.append(f"[#{m['id']} v{m['version']} {m['kind']}/{m['visibility']}] {text}")
    return "\n".join(lines)


def log_run(
    actor: str,
    mode: str,
    strategy: str,
    request_text: str,
    answer: str,
    tokens: int,
    latency_sec: float,
) -> None:
    """Persist each agent execution for restart-safe inspection and evaluation."""
    init_db()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO runs (actor, mode, strategy, request_text, answer, tokens, latency_sec, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (actor, mode, strategy, request_text, answer, tokens, latency_sec, time.time()),
        )


def test_persistence() -> dict[str, Any]:
    """Quick CLI test to verify SQLite read/write and actor isolation."""
    init_db()
    mid = add_memory(
        content="Aster received INR 80,000 against Invoice INV-2026-017 (INR 480,000).",
        matter="A",
        visibility="shared",
        kind="fact",
        source="petition.pdf",
    )
    return {
        "saved_memory_id": mid,
        "nisha_sees": len(retrieve_memories("Nisha")),
        "meera_sees": len(retrieve_memories("Meera")),
        "farah_sees": len(retrieve_memories("Farah")),
    }


if __name__ == "__main__":
    print(json.dumps(test_persistence(), indent=2))