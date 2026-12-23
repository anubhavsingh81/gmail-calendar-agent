import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from langgraph.checkpoint.memory import MemorySaver

from configurations.env_intializer import env
from configurations.config_registry import ConfigRegisterer
from configurations.logger import AppLogger
from agents.agent import InboxAgent
from routes.invoke_routes import router as invoke_router
from routes.google_auth_routes import router as google_auth_router

logger = AppLogger.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application startup: loading configurations")
    ConfigRegisterer.register_configs(env)

    app.state.agent_graph = InboxAgent(checkpointer=MemorySaver()).build_graph()

    logger.info("Application startup complete")
    yield
    logger.info("Application shutdown")


app = FastAPI(title="Inbox Agent", lifespan=lifespan)
app.include_router(invoke_router)
app.include_router(google_auth_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=True,
    )
