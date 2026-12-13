import datetime
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC
from string import Template
from zoneinfo import ZoneInfo

from models.message import Message, Role
from repositories.message_repository import MessageRepository
from services.chat import ChatService
from services.clock import Clock
from services.llm import LLMService
from services.models import LLMMessage
from services.prompt import SystemPrompt
from services.topic import ChooseTopicRequest, ChooseTopicResponse, TopicService


class FakeMessageRepository(MessageRepository):
    def __init__(
        self,
        seed: list[Message] | None = None,
    ):
        self.saved: list[Message] = list(seed or [])

    async def add(self, topic_id: uuid.UUID, role: Role, content: str) -> uuid.UUID:
        message_id = uuid.uuid4()
        self.saved.append(
            Message(
                id=message_id,
                topic_id=topic_id,
                role=role,
                content=content,
                created_at=datetime.datetime.now(datetime.UTC),
            )
        )
        return message_id

    async def list_recent(self, limit: int = 15) -> list[Message]:
        return sorted(self.saved, key=lambda m: m.created_at, reverse=True)[:limit]

    async def list_recent_by_topic_id(
        self, topic_id: uuid.UUID, limit: int = 15
    ) -> list[Message]:
        return sorted(
            (m for m in self.saved if m.topic_id == topic_id),
            key=lambda m: m.created_at,
            reverse=True,
        )[:limit]


class FakeLLMService(LLMService):
    def __init__(self, chunks: list[str]):
        self.chunks: list[str] = chunks
        self.received_messages: list[LLMMessage] = []

    async def stream_llm(
        self,
        model: str | None = None,
        temperature: float | None = None,
        messages: list[LLMMessage] | None = None,
    ):
        self.received_messages = messages or []
        for chunk in self.chunks:
            yield chunk


class FakeTopicService(TopicService):
    def __init__(self, topic_id: uuid.UUID, is_new: bool):
        self.topic = ChooseTopicResponse(topic_id=topic_id, is_new=is_new)
        self.request: ChooseTopicRequest | None = None

    async def choose_topic(self, request: ChooseTopicRequest) -> ChooseTopicResponse:
        self.request = request
        return self.topic


FIXED_NOW = datetime.datetime(2026, 12, 12, 23, 30, tzinfo=UTC)


class FakeClock(Clock):
    def __init__(self, now: datetime.datetime = FIXED_NOW):
        self._now = now

    def now(self) -> datetime.datetime:
        return self._now


def make_system_prompt(text="NOW=$now|ME=$about_me", about_me="tester") -> SystemPrompt:
    return SystemPrompt(Template(text), "test", about_me)


# System message content for the default ChatSetup: FIXED_NOW (23:30 UTC) shown
# in America/New_York, rendered into make_system_prompt()'s template.
EXPECTED_SYSTEM_CONTENT = "NOW=Saturday 12 December 2026, 18:30|ME=tester"


@dataclass(frozen=True)
class ChatSetup:
    service: ChatService
    repo: FakeMessageRepository
    llm: FakeLLMService
    topic: FakeTopicService
    clock: FakeClock

    @classmethod
    def create(
        cls,
        *,
        chunks: Sequence[str] = ("hi",),
        topic_id: uuid.UUID | None = None,
        topic_is_new: bool = False,
        seed: list[Message] | None = None,
        now: datetime.datetime = FIXED_NOW,
        tz: ZoneInfo | None = None,
    ) -> "ChatSetup":
        topic_id = topic_id or uuid.uuid4()
        repo = FakeMessageRepository(seed=seed)
        llm = FakeLLMService(chunks=list(chunks))
        topic = FakeTopicService(topic_id=topic_id, is_new=topic_is_new)
        clock = FakeClock(now=now)
        tz = tz if tz is not None else ZoneInfo("America/New_York")
        return cls(
            ChatService(
                message_repository=repo,
                llm_service=llm,
                topic_service=topic,
                system_prompt=make_system_prompt(),
                clock=clock,
                tz=tz,
            ),
            repo,
            llm,
            topic,
            clock,
        )
