import datetime
from uuid import UUID

import asyncpg

from models.message import Message, Role
from repositories.message_repository import MessageRepository


async def insert_topic(conn: asyncpg.Connection, topic_name: str) -> UUID:
    return await conn.fetchval(
        """
        INSERT INTO topic (title)
        VALUES
        ($1) RETURNING id
    """,
        topic_name,
    )


async def insert_message(
    conn: asyncpg.Connection,
    topic_id: UUID,
    role: Role,
    content: str,
    created_at: datetime.datetime,
):
    await conn.execute(
        """
        INSERT INTO messages (topic_id, role, content, created_at)
        VALUES
        ($1, $2, $3, $4)
    """,
        topic_id,
        role,
        content,
        created_at,
    )


async def test_add_should_add_message(
    conn: asyncpg.Connection, message_repo: MessageRepository
):
    # Arrange.
    expected_content = "message test"
    expected_topic_id = await insert_topic(conn=conn, topic_name="testing topic")

    # Act.
    actual_id = await message_repo.add(
        topic_id=expected_topic_id, role="system", content=expected_content
    )

    rows = await conn.fetch(
        query="""
            SELECT id, topic_id, role, content, created_at
            FROM messages m
        """,
    )
    actual_message = [Message.model_validate(dict(row)) for row in rows][0]

    # Assert.
    assert actual_message.content == expected_content
    assert actual_message.topic_id == expected_topic_id
    assert actual_message.role == "system"
    assert (
        await conn.fetchval(
            """
        SELECT COUNT(*) FROM messages WHERE id = $1
    """,
            actual_id,
        )
        == 1
    )


async def test_list_recent_should_return_recent_messages(
    conn: asyncpg.Connection, message_repo: MessageRepository
):
    # Arrange.
    limit = 5
    now = datetime.datetime.now()
    topic_id = await insert_topic(conn=conn, topic_name="testing topic")
    another_topic_id = await insert_topic(conn=conn, topic_name="testing topic")
    for i in range(7):
        await insert_message(
            conn=conn,
            topic_id=another_topic_id if i % 2 == 0 else topic_id,
            role="user" if i % 2 == 0 else "system",
            content=f"m{i}",
            created_at=now + datetime.timedelta(minutes=i),
        )

    # Act.
    recent_messages = await message_repo.list_recent(limit=limit)

    # Assert.
    assert [m.content for m in recent_messages] == ["m6", "m5", "m4", "m3", "m2"]


async def test_list_recent_by_topic_id_should_return_recent_message_for_topic(
    conn: asyncpg.Connection, message_repo: MessageRepository
):
    # Arrange.
    limit = 5
    now = datetime.datetime.now()
    topic_id = await insert_topic(conn=conn, topic_name="other topic")
    expected_topic_id = await insert_topic(conn=conn, topic_name="testing topic")
    for i in range(25):
        await insert_message(
            conn=conn,
            topic_id=expected_topic_id if i % 2 == 0 else topic_id,
            role="user" if i % 2 == 0 else "system",
            content=f"m{i}",
            created_at=now + datetime.timedelta(minutes=i),
        )

    # Act.
    recent_messages = await message_repo.list_recent_by_topic_id(
        topic_id=expected_topic_id, limit=limit
    )

    assert [m.content for m in recent_messages] == ["m24", "m22", "m20", "m18", "m16"]
    assert all(m.topic_id == expected_topic_id for m in recent_messages)
