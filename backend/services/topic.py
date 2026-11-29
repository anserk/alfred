import uuid

DEFAULT_TOPIC_UUID = uuid.UUID(hex="3f8c2a71-9d4e-4b6a-a1c5-7e20f9d84b13")

# class


class TopicService:
    def __init__(self):
        pass

    def choose_topic(self) -> uuid.UUID:
        return DEFAULT_TOPIC_UUID
