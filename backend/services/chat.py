from collections.abc import AsyncIterator

from models.message import Message
from repositories.message_repository import MessageRepository
from services.llm import LLMService
from services.models import LLMMessage
from services.topic import TopicService


def build_messages(
    history: list[Message], max_messages: int = 10000
) -> list[LLMMessage]:

    recent_history = history[-max_messages:]
    return [LLMMessage(role=m.role, content=m.content) for m in recent_history]


class ChatService:
    def __init__(
        self,
        message_repository: MessageRepository,
        llm_service: LLMService,
        topic_service: TopicService,
    ):
        self.message_repository = message_repository
        self.llm_service = llm_service
        self.topic_service = topic_service

    async def respond(
        self,
        message: str,
        model: str | None,
        temperature: float | None,
    ) -> AsyncIterator[str]:

        # Fetch recent messages, this messages will be used later on to
        # decide the 'message' topic.
        #
        # How many messages should we fetch? Does this number depends
        # on the length of the messages?
        #
        # For now I will keep things easy and fetch the last x messages.
        recent_messages = await self.message_repository.list_recent()

        # Get or create the topic.
        # Right now it return the default topic, but this is the step that would
        # - return an existing topic uuid
        # - create a new topic for the new 'conversation'
        # What should this return,
        # - Topic UUID
        # - Topic summary
        # - anything else? creation date, message_count, maybe tags?
        # What should this need in?
        # last message topic info?
        # time since last message?
        # time of day day
        # as some point we should check against tasks (like reminder and so that the assistant can create)
        topic_id = self.topic_service.choose_topic()

        await self.message_repository.add(topic_id, "user", message)

        # Now that we know the topic we can fetch the latest x messages related to that topic
        # again how many messages ...
        history = await self.message_repository.list_recent()

        messages = build_messages(history)

        async def generate_and_save():
            full_response = []
            # Wonder if the llm service should know the topic? can it help with tool selection?
            async for chunk in self.llm_service.stream_llm(
                model=model,
                temperature=temperature,
                messages=messages,
            ):
                full_response.append(chunk)
                yield chunk
            # Save after stream completes
            await self.message_repository.add(
                topic_id, "assistant", "".join(full_response)
            )

        return generate_and_save()
