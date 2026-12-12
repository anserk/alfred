from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from dependencies import get_chat_service, get_topic_service
from services.chat import ChatService
from services.topic import TopicService

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    model: str | None = None
    temperature: float | None = None


@router.post("/chat/stream")
async def chat_stream(
    req: ChatRequest,
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
    topic_service: Annotated[TopicService, Depends(get_topic_service)],
):
    chat_stream_generator = await chat_service.respond(
        message=req.message,
        model=req.model,
        temperature=req.temperature,
    )

    return StreamingResponse(
        content=chat_stream_generator,
        media_type="text/plain",
    )
