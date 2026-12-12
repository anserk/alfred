import uuid

import asyncpg

from models.topic import Topic

LIST_ALL = """
    SELECT id, title, summary, created_at
    FROM topic t
    ORDER BY created_at ASC
"""

INSERT_NEW = """
INSERT INTO topic (id, title, summary, created_at)
VALUES
($1, $2, $3, now())
"""

UPDATE = """
UPDATE topic
SET (updated_at, summary)
    = (now(), $2)
WHERE topic.id = $1
"""


class TopicRepository:
    def __init__(self, conn: asyncpg.Connection):
        self._conn = conn

    async def list_all(self) -> list[Topic]:
        """
        Return all topics
        """
        rows = await self._conn.fetch(LIST_ALL)
        return [Topic.model_validate(dict(row)) for row in rows]

    async def add(self, title: str, summary: str) -> None:
        """
        Save a new message into a conversation.
        """
        await self._conn.execute(INSERT_NEW, uuid.uuid4(), title, summary)
        return

    async def update(self, id: uuid.UUID, summary: str):
        await self._conn.execute(UPDATE, id, summary)
        return
