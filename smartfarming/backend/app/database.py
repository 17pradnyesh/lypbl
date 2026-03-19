"""
MongoDB database layer for logging predictions and sensor readings.

This uses Motor (async MongoDB driver) so it works naturally with FastAPI's
async request handlers.

Environment variables:
- MONGODB_URI: Mongo connection string (default: mongodb://localhost:27017)
- MONGODB_DB_NAME: database name (default: smartfarming)
"""

from __future__ import annotations

import os
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase


DEFAULT_MONGODB_URI = "mongodb://localhost:27017"
DEFAULT_DB_NAME = "smartfarming"

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


def get_mongodb_uri() -> str:
    return os.getenv("MONGODB_URI", DEFAULT_MONGODB_URI)


def get_db_name() -> str:
    return os.getenv("MONGODB_DB_NAME", DEFAULT_DB_NAME)


async def init_db() -> None:
    """
    Initialize MongoDB client and database reference.

    Also creates a couple of helpful indexes for faster browsing later.
    """
    global _client, _db
    if _client is not None and _db is not None:
        return

    _client = AsyncIOMotorClient(get_mongodb_uri())
    _db = _client[get_db_name()]

    # Indexes are best-effort; if Mongo isn't available, the app should surface the error.
    await _db["prediction_logs"].create_index([("created_at", -1)])
    await _db["sensor_logs"].create_index([("created_at", -1)])


async def close_db() -> None:
    """Close MongoDB client cleanly on shutdown."""
    global _client, _db
    if _client is not None:
        _client.close()
    _client = None
    _db = None


def get_db() -> AsyncIOMotorDatabase:
    """
    FastAPI dependency to access the database.

    Note: `init_db()` must have been called during app startup.
    """
    if _db is None:
        raise RuntimeError("MongoDB not initialized. Did you call init_db() on startup?")
    return _db

