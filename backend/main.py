import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from zoneinfo import ZoneInfo

import asyncpg
from fastapi import FastAPI

from routers import chat, topics
from services.prompt import load_system_prompt

DATABASE_URL = os.environ["DATABASE_URL"]

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    timezone = os.environ.get("TIMEZONE", "America/New_York")
    app.state.tz = ZoneInfo(timezone)
    app.state.system_prompt = load_system_prompt(Path("prompts"))
    app.state.db_pool = await asyncpg.create_pool(
        dsn=DATABASE_URL,
        min_size=2,
        max_size=10,
    )
    yield
    await app.state.db_pool.close()


app = FastAPI(lifespan=lifespan)
app.include_router(topics.router)
app.include_router(chat.router)
