from typing import Any

from pydantic import BaseModel

from models.message import Role


class LLMMessage(BaseModel):
    role: Role
    content: str | None = None
    tool_calls: list[Any] | None = None
    tool_call_id: str | None = None
