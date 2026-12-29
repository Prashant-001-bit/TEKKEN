import json
import sqlite3

from app.database import get_connection
from app.schemas.assistant import (
    ConversationCreate,
    ConversationMessageRead,
    ConversationRead,
)


def _conversation(row: sqlite3.Row | None) -> ConversationRead | None:
    return ConversationRead.model_validate(dict(row)) if row else None


def _message(row: sqlite3.Row | None) -> ConversationMessageRead | None:
    if row is None:
        return None
    item = dict(row)
    item["sources"] = json.loads(item["sources"] or "[]")
    return ConversationMessageRead.model_validate(item)


def create_conversation(payload: ConversationCreate) -> ConversationRead:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO assistant_conversations (programme_id, title) VALUES (?, ?)",
            (payload.programme_id, payload.title),
        )
        row = connection.execute(
            "SELECT * FROM assistant_conversations WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    result = _conversation(row)
    if result is None:
        raise RuntimeError("Conversation was inserted but could not be read back")
    return result


def get_conversation(conversation_id: int) -> ConversationRead | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM assistant_conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
    return _conversation(row)


def list_conversations(programme_id: int | None = None) -> list[ConversationRead]:
    query = "SELECT * FROM assistant_conversations"
    params: list[int] = []
    if programme_id is not None:
        query += " WHERE programme_id = ?"
        params.append(programme_id)
    query += " ORDER BY updated_at DESC, id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    return [_conversation(row) for row in rows if row is not None]


def add_message(conversation_id: int, role: str, content: str, sources: list[str]) -> ConversationMessageRead:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO assistant_messages (conversation_id, role, content, sources) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, json.dumps(sources)),
        )
        connection.execute(
            "UPDATE assistant_conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (conversation_id,),
        )
        row = connection.execute(
            "SELECT * FROM assistant_messages WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    result = _message(row)
    if result is None:
        raise RuntimeError("Assistant message was inserted but could not be read back")
    return result


def list_messages(conversation_id: int) -> list[ConversationMessageRead]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM assistant_messages WHERE conversation_id = ? ORDER BY id ASC",
            (conversation_id,),
        ).fetchall()
    return [_message(row) for row in rows if row is not None]
