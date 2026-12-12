from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

Role = Literal["system", "user", "assistant", "tool"]


class Message(BaseModel):
    id: UUID
    topic_id: UUID
    role: Role
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
