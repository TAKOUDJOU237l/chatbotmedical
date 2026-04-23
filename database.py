import sqlite3
import json
from datetime import datetime, timedelta
import os
import uuid

DB_PATH = os.getenv("DB_PATH", "medbot.db")
SESSION_RETENTION_WEEKS = int(os.getenv("SESSION_RETENTION_WEEKS", "8"))


def _cutoff_iso() -> str:
    cutoff = datetime.utcnow() - timedelta(weeks=SESSION_RETENTION_WEEKS)
    return cutoff.isoformat()


def _utcnow_iso() -> str:
    return datetime.utcnow().isoformat()


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Crée les tables si elles n'existent pas."""
    conn = get_conn()
    c = conn.cursor()

    # Sessions multiples par agent
    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id          TEXT PRIMARY KEY,
            agent_id    TEXT NOT NULL,
            created_at  TEXT NOT NULL,
            updated_at  TEXT NOT NULL
        )
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_sessions_agent_id ON sessions(agent_id)")

    # Session active par agent
    c.execute("""
        CREATE TABLE IF NOT EXISTS current_sessions (
            agent_id    TEXT PRIMARY KEY,
            session_id  TEXT NOT NULL,
            updated_at  TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        )
    """)

    # Messages de chaque session
    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT NOT NULL,
            agent_id    TEXT NOT NULL,
            role        TEXT NOT NULL,
            content     TEXT NOT NULL,
            created_at  TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        )
    """)

    # Favoris = conversations entières sauvegardées
    c.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id    TEXT NOT NULL,
            title       TEXT NOT NULL,
            messages    TEXT NOT NULL,
            created_at  TEXT NOT NULL
        )
    """)

    _migrate_unique_agent_sessions(c)

    conn.commit()
    conn.close()

    # Nettoie les messages très anciens selon la rétention configurée.
    cleanup_old_messages()
    cleanup_old_sessions()


def _migrate_unique_agent_sessions(c):
    """Migre l'ancien schéma (1 session UNIQUE par agent) vers multi-sessions."""
    index_rows = c.execute("PRAGMA index_list(sessions)").fetchall()
    has_unique_agent_idx = False

    for idx in index_rows:
        if not idx["unique"]:
            continue
        idx_name = idx["name"]
        cols = [col["name"] for col in c.execute(f"PRAGMA index_info('{idx_name}')").fetchall()]
        if cols == ["agent_id"]:
            has_unique_agent_idx = True
            break

    if has_unique_agent_idx:
        c.execute("""
            CREATE TABLE IF NOT EXISTS sessions_v2 (
                id          TEXT PRIMARY KEY,
                agent_id    TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                updated_at  TEXT NOT NULL
            )
        """)
        c.execute("""
            INSERT INTO sessions_v2 (id, agent_id, created_at, updated_at)
            SELECT id, agent_id, created_at, updated_at FROM sessions
        """)
        c.execute("DROP TABLE sessions")
        c.execute("ALTER TABLE sessions_v2 RENAME TO sessions")
        c.execute("CREATE INDEX IF NOT EXISTS idx_sessions_agent_id ON sessions(agent_id)")

    # Toujours reconstruire current_sessions depuis les sessions existantes.
    c.execute("DELETE FROM current_sessions")
    latest_rows = c.execute("""
        SELECT s.agent_id, s.id, s.updated_at
        FROM sessions s
        JOIN (
            SELECT agent_id, MAX(updated_at) AS max_updated
            FROM sessions
            GROUP BY agent_id
        ) latest
            ON latest.agent_id = s.agent_id
           AND latest.max_updated = s.updated_at
    """).fetchall()

    for row in latest_rows:
        c.execute(
            "INSERT OR REPLACE INTO current_sessions (agent_id, session_id, updated_at) VALUES (?,?,?)",
            (row["agent_id"], row["id"], row["updated_at"]),
        )


# ─── Sessions ────────────────────────────────────────────────────────────────

def get_or_create_session(agent_id: str) -> str:
    """Retourne la session active pour cet agent, ou en crée une nouvelle."""
    cleanup_old_messages(agent_id)
    cleanup_old_sessions(agent_id)

    conn = get_conn()
    c = conn.cursor()
    row = c.execute(
        "SELECT session_id FROM current_sessions WHERE agent_id = ?",
        (agent_id,),
    ).fetchone()

    if row:
        session_id = row["session_id"]
    else:
        session_id = _create_new_session_for_agent(c, agent_id)

    conn.commit()
    conn.close()
    return session_id


def _create_new_session_for_agent(c, agent_id: str) -> str:
    now = _utcnow_iso()
    session_id = f"{agent_id}_{uuid.uuid4().hex[:12]}"
    c.execute(
        "INSERT INTO sessions (id, agent_id, created_at, updated_at) VALUES (?,?,?,?)",
        (session_id, agent_id, now, now),
    )
    c.execute(
        "INSERT OR REPLACE INTO current_sessions (agent_id, session_id, updated_at) VALUES (?,?,?)",
        (agent_id, session_id, now),
    )
    return session_id


def create_new_session(agent_id: str) -> str:
    """Crée une nouvelle session active sans supprimer les anciennes."""
    conn = get_conn()
    c = conn.cursor()
    session_id = _create_new_session_for_agent(c, agent_id)
    conn.commit()
    conn.close()
    return session_id


def reset_session(agent_id: str) -> str:
    """Compatibilité: démarre une nouvelle session sans effacer les anciennes."""
    return create_new_session(agent_id)


def set_current_session(agent_id: str, session_id: str) -> bool:
    conn = get_conn()
    c = conn.cursor()
    exists = c.execute(
        "SELECT 1 FROM sessions WHERE id = ? AND agent_id = ?",
        (session_id, agent_id),
    ).fetchone()
    if not exists:
        conn.close()
        return False

    now = _utcnow_iso()
    c.execute(
        "INSERT OR REPLACE INTO current_sessions (agent_id, session_id, updated_at) VALUES (?,?,?)",
        (agent_id, session_id, now),
    )
    conn.commit()
    conn.close()
    return True


def list_sessions(agent_id: str) -> list:
    conn = get_conn()
    c = conn.cursor()

    current_row = c.execute(
        "SELECT session_id FROM current_sessions WHERE agent_id = ?",
        (agent_id,),
    ).fetchone()
    current_id = current_row["session_id"] if current_row else None

    rows = c.execute(
        """
        SELECT s.id, s.created_at, s.updated_at, COUNT(m.id) AS message_count
        FROM sessions s
        LEFT JOIN messages m ON m.session_id = s.id AND m.created_at >= ?
        WHERE s.agent_id = ?
        GROUP BY s.id, s.created_at, s.updated_at
        ORDER BY s.updated_at DESC
        """,
        (_cutoff_iso(), agent_id),
    ).fetchall()
    conn.close()

    return [
        {
            "id": row["id"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "message_count": row["message_count"],
            "is_current": row["id"] == current_id,
        }
        for row in rows
    ]


# ─── Messages ────────────────────────────────────────────────────────────────

def save_message(session_id: str, agent_id: str, role: str, content: str):
    conn = get_conn()
    now = datetime.utcnow().isoformat()
    conn.execute(
        "INSERT INTO messages (session_id, agent_id, role, content, created_at) VALUES (?,?,?,?,?)",
        (session_id, agent_id, role, content, now)
    )
    conn.execute(
        "UPDATE sessions SET updated_at = ? WHERE id = ?",
        (now, session_id)
    )
    conn.execute(
        "DELETE FROM messages WHERE agent_id = ? AND created_at < ?",
        (agent_id, _cutoff_iso())
    )
    conn.commit()
    conn.close()


def get_history(agent_id: str, session_id: str = None) -> list:
    """Retourne l'historique de la session active (ou d'une session donnée)."""
    if not session_id:
        session_id = get_or_create_session(agent_id)

    conn = get_conn()
    rows = conn.execute(
        """
        SELECT role, content
        FROM messages
        WHERE agent_id = ? AND session_id = ? AND created_at >= ?
        ORDER BY id ASC
        """,
        (agent_id, session_id, _cutoff_iso())
    ).fetchall()
    conn.close()
    return [{"role": r["role"], "content": r["content"]} for r in rows]


def cleanup_old_messages(agent_id: str = None):
    conn = get_conn()
    cutoff = _cutoff_iso()

    if agent_id:
        conn.execute(
            "DELETE FROM messages WHERE agent_id = ? AND created_at < ?",
            (agent_id, cutoff)
        )
    else:
        conn.execute(
            "DELETE FROM messages WHERE created_at < ?",
            (cutoff,)
        )

    conn.commit()
    conn.close()


def cleanup_old_sessions(agent_id: str = None):
    conn = get_conn()
    cutoff = _cutoff_iso()

    if agent_id:
        conn.execute(
            """
            DELETE FROM sessions
            WHERE agent_id = ?
              AND updated_at < ?
              AND id NOT IN (
                  SELECT session_id FROM current_sessions WHERE agent_id = ?
              )
            """,
            (agent_id, cutoff, agent_id),
        )
    else:
        conn.execute(
            """
            DELETE FROM sessions
            WHERE updated_at < ?
              AND id NOT IN (SELECT session_id FROM current_sessions)
            """,
            (cutoff,),
        )

    conn.commit()
    conn.close()


# ─── Favoris ─────────────────────────────────────────────────────────────────

def save_favorite(agent_id: str, title: str, messages: list) -> int:
    conn = get_conn()
    now = datetime.utcnow().isoformat()
    cur = conn.execute(
        "INSERT INTO favorites (agent_id, title, messages, created_at) VALUES (?,?,?,?)",
        (agent_id, title, json.dumps(messages, ensure_ascii=False), now)
    )
    fav_id = cur.lastrowid
    conn.commit()
    conn.close()
    return fav_id


def get_favorites(agent_id: str = None) -> list:
    conn = get_conn()
    if agent_id:
        rows = conn.execute(
            "SELECT id, agent_id, title, messages, created_at FROM favorites WHERE agent_id = ? ORDER BY id DESC",
            (agent_id,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, agent_id, title, messages, created_at FROM favorites ORDER BY id DESC"
        ).fetchall()
    conn.close()
    return [
        {
            "id": r["id"],
            "agent_id": r["agent_id"],
            "title": r["title"],
            "messages": json.loads(r["messages"]),
            "created_at": r["created_at"]
        }
        for r in rows
    ]


def delete_favorite(fav_id: int) -> bool:
    conn = get_conn()
    cur = conn.execute("DELETE FROM favorites WHERE id = ?", (fav_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0