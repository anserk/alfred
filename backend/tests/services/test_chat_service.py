import datetime
import uuid
from collections.abc import AsyncIterator

from models.message import Message, Role
from tests.services.fakes import EXPECTED_SYSTEM_CONTENT, FIXED_NOW, ChatSetup


def make_message(
    topic_id: uuid.UUID, role: Role, content: str, minutes_ago: int = 0
) -> Message:
    return Message(
        id=uuid.uuid4(),
        topic_id=topic_id,
        role=role,
        content=content,
        created_at=datetime.datetime.now(tz=datetime.UTC)
        - datetime.timedelta(minutes=minutes_ago),
    )


async def consume_response(iterator: AsyncIterator[str]) -> str:
    return "".join([chunk async for chunk in iterator])


async def test_respond_should_stream_response() -> None:
    # Arrange.
    setup = ChatSetup.create(chunks=["h", "i"])

    # Act.
    stream = await setup.service.respond(message="hello", model=None, temperature=None)
    actual = await consume_response(iterator=stream)

    # Assert.
    assert actual == "hi"


async def test_respond_should_save_message_under_correct_topic() -> None:
    # Arrange.
    expected_topic_id: uuid.UUID = uuid.uuid4()
    setup = ChatSetup.create(chunks=["h", "i"], topic_id=expected_topic_id)

    # Act.
    stream = await setup.service.respond(message="hello", model=None, temperature=None)
    _ = await consume_response(iterator=stream)

    # Assert.
    saved_message: Message = next(
        filter(
            lambda x: x.content == "hello",
            setup.repo.saved,
        ),
    )
    assert saved_message.topic_id == expected_topic_id
    assert saved_message.role == "user"


async def test_respond_should_call_llm_with_topic_history_oldest_message_first() -> (
    None
):
    # Arrange.
    expected_topic_id: uuid.UUID = uuid.uuid4()
    expected_messages: list[Message] = [
        make_message(
            topic_id=expected_topic_id,
            role="assistant",
            content="m1",
            minutes_ago=2,
        ),
        make_message(
            topic_id=expected_topic_id,
            role="user",
            content="m2",
            minutes_ago=1,
        ),
    ]

    other_topic_id = uuid.uuid4()
    other_messages: list[Message] = [
        make_message(topic_id=other_topic_id, role="system", content="om1")
    ]
    setup = ChatSetup.create(
        chunks=["h", "i"],
        topic_id=expected_topic_id,
        seed=expected_messages + other_messages,
    )

    # Act.
    stream = await setup.service.respond(message="hello", model=None, temperature=None)
    _ = await consume_response(iterator=stream)

    # Assert.
    # Only messages for expected_topic, and sorted.
    assert [(m.role, m.content) for m in setup.llm.received_messages] == [
        ("system", EXPECTED_SYSTEM_CONTENT),
        ("assistant", "m1"),
        ("user", "m2"),
        ("user", "hello"),
    ]


async def test_respond_should_save_message_after_stream_is_consumed() -> None:
    # Arrange.
    expected_topic_id: uuid.UUID = uuid.uuid4()
    setup = ChatSetup.create(chunks=["h", "i"], topic_id=expected_topic_id)
    stream = await setup.service.respond(message="hello", model=None, temperature=None)

    assert len(setup.repo.saved) == 1

    # Act.
    _ = await consume_response(iterator=stream)

    # Assert.
    actual = setup.repo.saved[-1]
    assert (actual.topic_id, actual.role, actual.content) == (
        expected_topic_id,
        "assistant",
        "hi",
    )


async def test_respond_should_call_choose_topic_correct_request() -> None:
    # Arrange.
    expected_message = "hello"
    expected_topic_id: uuid.UUID = uuid.uuid4()
    expected_messages: list[Message] = [
        make_message(
            topic_id=expected_topic_id,
            role="system",
            content="m1",
            minutes_ago=2,
        ),
        make_message(
            topic_id=expected_topic_id,
            role="user",
            content="m2",
            minutes_ago=1,
        ),
    ]

    other_topic_id = uuid.uuid4()
    other_messages: list[Message] = [
        make_message(
            topic_id=other_topic_id,
            role="system",
            content="om1",
        )
    ]
    setup = ChatSetup.create(
        chunks=["h", "i"],
        topic_id=expected_topic_id,
        seed=expected_messages + other_messages,
    )

    # Act.
    stream = await setup.service.respond(
        message=expected_message, model=None, temperature=None
    )
    _ = await consume_response(iterator=stream)

    # Assert.
    # Should pass current message + recent messages.
    assert setup.topic.request is not None
    assert setup.topic.request.message == expected_message

    assert [(m.role, m.content) for m in setup.topic.request.recent_messages] == [
        ("system", "om1"),
        ("user", "m2"),
        ("system", "m1"),
    ]


async def test_respond_should_send_system_prompt_with_clock_time_first() -> None:
    # Arrange.
    setup = ChatSetup.create(now=FIXED_NOW)

    # Act.
    stream = await setup.service.respond(message="hello", model=None, temperature=None)
    _ = await consume_response(iterator=stream)

    # Assert.
    # Clock, timezone and prompt are wired through the service.
    first = setup.llm.received_messages[0]
    assert first.role == "system"
    assert first.content == EXPECTED_SYSTEM_CONTENT
