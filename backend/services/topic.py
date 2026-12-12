import uuid
from dataclasses import dataclass

from models.message import Message

DEFAULT_TOPIC_UUID = uuid.UUID(hex="3f8c2a71-9d4e-4b6a-a1c5-7e20f9d84b13")


@dataclass(frozen=True)
class ChooseTopicRequest:
    message: str
    recent_messages: list[Message]


@dataclass(frozen=True)
class ChooseTopicResponse:
    topic_id: uuid.UUID
    is_new: bool


class TopicService:
    def __init__(self):
        pass

    async def choose_topic(
        self,
        request: ChooseTopicRequest,
    ) -> ChooseTopicResponse:
        """Choose an existing topic or creates a new one for a given message and
        a list of recent messages.
        The list of recent messages is ordered by newest first.

        Args:
            request: an object with the new `message` and a list of `recent_messages`

        Returns:
            The chosen topic id and a flag indicating if it was just created.
        """

        # Are recent messages and new message enough to choose a conversation topic?
        # For now lets use a single default topic.
        return ChooseTopicResponse(topic_id=DEFAULT_TOPIC_UUID, is_new=False)
