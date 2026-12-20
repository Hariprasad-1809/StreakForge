from contextlib import asynccontextmanager
import logging
import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.analytics_routes import analytics_router
from app.api.routes import router
from app.core.config import AUTO_CREATE_TABLES, CORS_ORIGINS
from app.core.logging_config import configure_logging
from app.db.database import Base, engine
from app.services.scheduler import shutdown_scheduler, start_scheduler

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    t_start = time.perf_counter()
    logger.info("StreakForge backend starting up")

    try:
        if AUTO_CREATE_TABLES:
            t_db = time.perf_counter()
            Base.metadata.create_all(bind=engine)
            logger.info("Database schema verified in %.1fms", (time.perf_counter() - t_db) * 1000)

        t_sched = time.perf_counter()
        start_scheduler()
        logger.info("Background scheduler started in %.1fms", (time.perf_counter() - t_sched) * 1000)
        logger.info("Startup completed in %.1fms", (time.perf_counter() - t_start) * 1000)

        yield
    finally:
        t_stop = time.perf_counter()
        shutdown_scheduler()
        engine.dispose()
        logger.info("StreakForge backend shut down cleanly in %.1fms", (time.perf_counter() - t_stop) * 1000)


app = FastAPI(title="StreakForge API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(analytics_router)
