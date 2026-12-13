import os
from collections.abc import AsyncIterator
from typing import Annotated
from zoneinfo import ZoneInfo

import asyncpg
from fastapi import Depends, Request

from db.unit_of_work import UnitOfWork
from repositories.message_repository import MessageRepository
from repositories.topic_repository import TopicRepository
from services.chat import ChatService
from services.clock import Clock
from services.llm import LLMService
from services.prompt import SystemPrompt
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


def get_system_prompt(request: Request) -> SystemPrompt:
    return request.app.state.system_prompt


def get_timezone(equest: Request) -> ZoneInfo:
    return request.app.state.system_prompt
    TIME_ZONE = os.environ.get("TIMEZONE", "America/New_York")
    return ZoneInfo(TIME_ZONE)


def get_chat_service(
    message_repository: Annotated[MessageRepository, Depends(get_message_repo)],
    llm_service: Annotated[LLMService, Depends(get_llm_service)],
    topic_service: Annotated[TopicService, Depends(get_topic_service)],
    clock: Annotated[Clock, Depends(get_clock)],
    system_prompt: Annotated[SystemPrompt, Depends(get_system_prompt)],
    tz: Annotated[ZoneInfo, Depends(get_timezone)],
) -> ChatService:
    return ChatService(
        message_repository=message_repository,
        llm_service=llm_service,
        topic_service=topic_service,
        system_prompt=system_prompt,
        clock=clock,
        tz=tz,
    )
