import asyncio
import os
from collections.abc import AsyncIterator
from typing import Annotated

import asyncpg
from fastapi import Depends, Request

from db.unit_of_work import UnitOfWork
from repositories.message_repository import MessageRepository
from repositories.topic_repository import TopicRepository
from services.chat import ChatService
from services.llm import LLMService

title_queue: asyncio.Queue[str] = asyncio.Queue()


def get_uow(request: Request) -> UnitOfWork:
    return UnitOfWork(request.app.state.db_pool)


async def get_db(request: Request) -> AsyncIterator[asyncpg.Connection]:
    async with request.app.state.db_pool.acquire() as conn:
        yield conn


def get_message_repo(
    conn: Annotated[asyncpg.Connection, Depends(get_db)],
) -> MessageRepository:
    return MessageRepository(conn)


def get_topic_repo(
    conn: Annotated[asyncpg.Connection, Depends(get_db)],
) -> TopicRepository:
    return TopicRepository(conn)


def get_llm_service():
    return LLMService(base_url=os.environ["BASE_URL"])


def get_title_queue() -> asyncio.Queue[str]:
    return title_queue


def get_chat_service(
    message_repository: Annotated[MessageRepository, Depends(get_message_repo)],
    llm_service: Annotated[LLMService, Depends(get_llm_service)],
    title_queue: Annotated[asyncio.Queue[str], Depends(get_title_queue)],
) -> ChatService:
    return ChatService(
        message_repository=message_repository,
        llm_service=llm_service,
        title_queue=title_queue,
    )
