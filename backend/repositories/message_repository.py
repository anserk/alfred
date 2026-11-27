import uuid

import asyncpg

from models.message import Message, Role

LIST_ALL = """
    SELECT id, topic_id, role, content, created_at
    FROM messages m
    ORDER BY created_at ASC
    limit $1
"""

INSERT_NEW = """
INSERT INTO messages (topic_id, role, content)
VALUES
($1, $2, $3)
"""


class MessageRepository:
    def __init__(self, conn: asyncpg.Connection):
        self._conn = conn

    async def list_all(self) -> list[Message]:
        """
        Return all messages
        """
        rows = await self._conn.fetch(LIST_ALL, 1000)
        return [Message.model_validate(dict(row)) for row in rows]

    async def add(self, topic_id: uuid.UUID, role: Role, content: str) -> None:
        """
        Save a new message into a conversation.
        """
        await self._conn.execute(INSERT_NEW, topic_id, role, content)
        return
