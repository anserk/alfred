import datetime
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from models.message import Message, Role
from repositories.message_repository import MessageRepository
from services.chat import ChatService
from services.llm import LLMService
from services.models import LLMMessage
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


@dataclass(frozen=True)
class ChatSetup:
    service: ChatService
    repo: FakeMessageRepository
    llm: FakeLLMService
    topic: FakeTopicService

    @classmethod
    def create(
        cls,
        *,
        chunks: Sequence[str] = ("hi",),
        topic_id: uuid.UUID | None = None,
        topic_is_new: bool = False,
        seed: list[Message] | None = None,
    ) -> "ChatSetup":
        topic_id = topic_id or uuid.uuid4()
        repo = FakeMessageRepository(seed=seed)
        llm = FakeLLMService(chunks=list(chunks))
        topic = FakeTopicService(topic_id=topic_id, is_new=topic_is_new)
        return cls(
            ChatService(message_repository=repo, llm_service=llm, topic_service=topic),
            repo,
            llm,
            topic,
        )
