"""MongoDB connection lifecycle using PyMongo Async (AsyncMongoClient)."""

import logging
import time
from typing import Optional

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.core.config import Settings

logger = logging.getLogger("civicmind.database")


class MongoDBManager:
    """Manages a single shared AsyncMongoClient pool for the FastAPI application."""

    def __init__(self) -> None:
        self.client: Optional[AsyncMongoClient] = None
        self.db_name: str = "civicmind_ai"

    async def connect(self, settings: Settings) -> bool:
        """Initialize AsyncMongoClient and verify connectivity with a ping."""
        self.db_name = settings.mongodb_db_name
        self.client = AsyncMongoClient(
            settings.mongodb_uri,
            maxPoolSize=settings.mongodb_max_pool_size,
            minPoolSize=settings.mongodb_min_pool_size,
            serverSelectionTimeoutMS=settings.mongodb_connect_timeout_ms,
            connectTimeoutMS=settings.mongodb_connect_timeout_ms,
        )

        connected, latency_ms, error = await self.ping()
        if connected:
            logger.info(
                "Connected to MongoDB database '%s' in %.2f ms (PyMongo Async).",
                self.db_name,
                latency_ms or 0.0,
            )
            return True

        logger.warning(
            "MongoDB connection could not be verified at startup: %s. "
            "API will start in degraded mode until MongoDB is reachable.",
            error,
        )
        return False

    async def disconnect(self) -> None:
        """Close the AsyncMongoClient cleanly on shutdown."""
        if self.client is not None:
            await self.client.close()
            self.client = None
            logger.info("MongoDB AsyncMongoClient connection closed.")

    def get_database(self) -> AsyncDatabase:
        """Return the configured AsyncDatabase handle."""
        if self.client is None:
            raise RuntimeError("MongoDB client has not been initialized.")
        return self.client[self.db_name]

    async def ping(self) -> tuple[bool, Optional[float], Optional[str]]:
        """Run an admin ping command and return (connected, latency_ms, error)."""
        if self.client is None:
            return False, None, "MongoDB client is not initialized."

        start = time.perf_counter()
        try:
            await self.client.admin.command("ping")
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return True, latency_ms, None
        except PyMongoError as exc:
            return False, None, str(exc)


mongodb_manager = MongoDBManager()
