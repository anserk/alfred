import uuid

import asyncpg

from models.message import Message, Role

LIST_RECENT = """
    SELECT id, topic_id, role, content, created_at
    FROM messages m
    ORDER BY created_at DESC
    limit $1
"""

INSERT_NEW = """
    INSERT INTO messages (topic_id, role, content)
    VALUES ($1, $2, $3)
    RETURNING id
"""

LIST_RECENT_BY_TOPIC = """
    SELECT id, topic_id, role, content, created_at
    FROM messages m
    WHERE topic_id = $1
    ORDER BY created_at DESC
    limit $2
"""


class MessageRepository:
    def __init__(self, conn: asyncpg.Connection):
        self._conn = conn

    async def add(self, topic_id: uuid.UUID, role: Role, content: str) -> uuid.UUID:
        """Adds a new message to a given topic `topic_id` and returns its id.

        Args:
            topic_id: The topic id.
            role: Who created the message.
            content: The content of the message.

        Returns:
            The newly created message id.
        """
        return await self._conn.fetchval(INSERT_NEW, topic_id, role, content)

    async def list_recent(self, limit: int = 15) -> list[Message]:
        """Returns the last `limit` messages across all topics, newest first.

        Args:
            limit: Maximum number of messages to return.
        """
        rows = await self._conn.fetch(LIST_RECENT, limit)
        return [Message.model_validate(dict(row)) for row in rows]

    async def list_recent_by_topic_id(
        self, topic_id: uuid.UUID, limit: int = 15
    ) -> list[Message]:
        """Returns the last `limit` messages for a given topic `topic_id`,
        newest first.

        Args:
            topic_id: The topic id.
            limit: Maximum number of messages to return.
        """
        rows = await self._conn.fetch(LIST_RECENT_BY_TOPIC, topic_id, limit)
        return [Message.model_validate(dict(row)) for row in rows]
