import logging
from collections.abc import AsyncIterator
from datetime import datetime
from zoneinfo import ZoneInfo

from models.message import Message
from repositories.message_repository import MessageRepository
from services.clock import Clock
from services.llm import LLMService
from services.models import LLMMessage
from services.prompt import SystemPrompt
from services.topic import ChooseTopicRequest, TopicService

logger = logging.getLogger(__name__)

TIME_ZONE = "America/New_York"
tz = ZoneInfo(TIME_ZONE)

# I am still currently experiment on how many recent messages I should get,
# so keep it as const here.
RECENT_MESSAGES_LIMIT = 15
HISTORY_MESSAGES_LIMIT = 15


def _build_messages(
    history: list[Message], system_prompt: SystemPrompt, now: str
) -> list[LLMMessage]:

    # Inject substitution into prompt.
    prompt = system_prompt.template.substitute(now=now, about_me=system_prompt.about_me)
    system_message = LLMMessage(role="system", content=prompt)

    return [
        system_message,
        *(LLMMessage(role=m.role, content=m.content) for m in history),
    ]


def _format_now(now: datetime, tz: ZoneInfo) -> str:
    return now.astimezone(tz).strftime("%A %d %B %Y, %H:%M")


class ChatService:
    def __init__(
        self,
        message_repository: MessageRepository,
        llm_service: LLMService,
        topic_service: TopicService,
        system_prompt: SystemPrompt,
        clock: Clock,
    ):
        self.message_repository = message_repository
        self.llm_service = llm_service
        self.topic_service = topic_service
        self.system_prompt = system_prompt
        self.clock = clock

    async def respond(
        self,
        message: str,
        model: str | None,
        temperature: float | None,
    ) -> AsyncIterator[str]:
        now = _format_now(now=self.clock.now(), tz=tz)

        # Fetch recent messages, this messages will be used later on to
        # decide the 'message' topic.
        # How many messages should we fetch? Does this number depends
        # on the length of the messages?
        recent_messages = await self.message_repository.list_recent(
            limit=RECENT_MESSAGES_LIMIT
        )

        # Get or create the topic for the message.
        topic = await self.topic_service.choose_topic(
            ChooseTopicRequest(message=message, recent_messages=recent_messages)
        )

        await self.message_repository.add(
            topic_id=topic.topic_id, role="user", content=message
        )

        # Get recent messages for the topic in order to create context for the llm.
        # Invert messages as they are newest first from the repository response but LLM
        # should read conversation from the start.
        history = (
            await self.message_repository.list_recent_by_topic_id(
                topic_id=topic.topic_id, limit=HISTORY_MESSAGES_LIMIT
            )
        )[::-1]

        messages = _build_messages(
            history=history, system_prompt=self.system_prompt, now=now
        )

        async def generate_and_save():
            full_response = []
            async for chunk in self.llm_service.stream_llm(
                model=model,
                temperature=temperature,
                messages=messages,
            ):
                full_response.append(chunk)
                yield chunk
            # Save after stream completes.
            await self.message_repository.add(
                topic_id=topic.topic_id,
                role="assistant",
                content="".join(full_response),
            )

        return generate_and_save()
