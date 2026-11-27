import asyncio
import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

from dependencies import get_chat_service, get_title_queue
from services.chat import DEFAULT_TOPIC_UUID, ChatService

router = APIRouter()


class ChatRequest(BaseModel):
    topic_id: uuid.UUID
    message: str
    model: str | None = None
    temperature: float | None = None


@router.post("/chat/stream")
async def chat_stream(
    req: ChatRequest, chat_service: Annotated[ChatService, Depends(get_chat_service)]
):
    chat_stream_generator = await chat_service.chat_stream(
        topic_id=req.topic_id or DEFAULT_TOPIC_UUID,
        message=req.message,
        model=req.model,
        temperature=req.temperature,
    )

    return StreamingResponse(
        content=chat_stream_generator,
        media_type="text/plain",
    )


@router.get("/chat/getTitle", response_class=EventSourceResponse)
async def get_title(
    title_queue: Annotated[asyncio.Queue[str], Depends(get_title_queue)],
):
    yield ServerSentEvent(
        event="title.updated",
        data=json.dumps({"title": "Welcome to Alfred"}),
    )

    while True:
        title = await title_queue.get()
        yield ServerSentEvent(
            event="title.updated",
            data=json.dumps({"title": title}),
        )
