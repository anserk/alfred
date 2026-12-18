import datetime
import uuid
from datetime import UTC
from zoneinfo import ZoneInfo

import pytest

from models.message import Message, Role
from services.chat import _build_messages, _format_now
from tests.services.fakes import make_system_prompt

NEW_YORK = ZoneInfo("America/New_York")
ROME = ZoneInfo("Europe/Rome")


def make_message(role: Role, content: str) -> Message:
    return Message(
        id=uuid.uuid4(),
        topic_id=uuid.uuid4(),
        role=role,
        content=content,
        created_at=datetime.datetime.now(UTC),
    )


@pytest.mark.parametrize(
    ("now", "tz", "expected"),
    [
        # Same instant, same calendar day.
        (
            datetime.datetime(2026, 12, 12, 23, 30, tzinfo=UTC),
            NEW_YORK,
            "Saturday 12 December 2026, 18:30",
        ),
        # East of UTC: the date has already rolled over.
        (
            datetime.datetime(2026, 12, 12, 23, 30, tzinfo=UTC),
            ROME,
            "Sunday 13 December 2026, 00:30",
        ),
        # West of UTC: UTC is past midnight, New York is still the day before.
        (
            datetime.datetime(2026, 12, 13, 3, 30, tzinfo=UTC),
            NEW_YORK,
            "Saturday 12 December 2026, 22:30",
        ),
        # Summer time: New York is UTC-4, not UTC-5.
        (
            datetime.datetime(2026, 7, 12, 3, 30, tzinfo=UTC),
            NEW_YORK,
            "Saturday 11 July 2026, 23:30",
        ),
    ],
    ids=["ny-same-day", "rome-rolled-over", "ny-day-before", "ny-summer-time"],
)
def test_format_now_should_show_local_weekday_date_and_time(
    now: datetime.datetime, tz: ZoneInfo, expected: str
) -> None:
    # Act.
    formatted = _format_now(now=now, tz=tz)

    # Assert.
    assert formatted == expected


def test_build_messages_should_put_rendered_system_prompt_first() -> None:
    # Arrange.
    system_prompt = make_system_prompt(text="NOW=$now|ME=$about_me", about_me="me")

    # Act.
    messages = _build_messages(history=[], system_prompt=system_prompt, now="today")

    # Assert.
    assert messages[0].role == "system"
    assert messages[0].content == "NOW=today|ME=me"


def test_build_messages_should_keep_history_unchanged_after_system_prompt() -> None:
    # Arrange.
    history = [
        make_message(role="user", content="first"),
        make_message(role="assistant", content="second"),
        make_message(role="user", content="third"),
    ]

    # Act.
    messages = _build_messages(
        history=history, system_prompt=make_system_prompt(), now="today"
    )

    # Assert.
    assert [(m.role, m.content) for m in messages[1:]] == [
        ("user", "first"),
        ("assistant", "second"),
        ("user", "third"),
    ]


def test_build_messages_should_return_only_system_prompt_for_empty_history() -> None:
    # Act.
    messages = _build_messages(
        history=[], system_prompt=make_system_prompt(), now="today"
    )

    # Assert.
    assert [m.role for m in messages] == ["system"]
