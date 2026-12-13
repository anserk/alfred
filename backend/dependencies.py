import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated

import asyncpg
from fastapi import Depends, Request

from db.unit_of_work import UnitOfWork
from repositories.message_repository import MessageRepository
from repositories.topic_repository import TopicRepository
from services.chat import ChatService
from services.clock import Clock
from services.llm import LLMService
from services.prompt import load_system_prompt
from services.topic import TopicService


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


def get_topic_service() -> TopicService:
    return TopicService()


def get_clock() -> Clock:
    return Clock()


def get_chat_service(
    message_repository: Annotated[MessageRepository, Depends(get_message_repo)],
    llm_service: Annotated[LLMService, Depends(get_llm_service)],
    topic_service: Annotated[TopicService, Depends(get_topic_service)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> ChatService:
    return ChatService(
        message_repository=message_repository,
        llm_service=llm_service,
        topic_service=topic_service,
        # TODO: add to app state lifespan.
        system_prompt=load_system_prompt(Path("prompts")),
        clock=clock,
    )
