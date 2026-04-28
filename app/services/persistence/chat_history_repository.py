from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import certifi
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection


class ChatHistoryRepository:
    def __init__(self, mongo_url: str, database_name: str, collection_name: str) -> None:
        self._mongo_url = mongo_url
        self._database_name = database_name
        self._collection_name = collection_name
        self._client: AsyncIOMotorClient | None = None

    def _collection(self) -> AsyncIOMotorCollection:
        if not self._mongo_url:
            raise RuntimeError("MONGODB_ATLAS_URL is not configured.")
        if self._client is None:
            # Use certifi CA bundle to avoid local OpenSSL trust-store issues.
            self._client = AsyncIOMotorClient(self._mongo_url, tlsCAFile=certifi.where())
        return self._client[self._database_name][self._collection_name]

    async def save_chat(
        self,
        user_query: str,
        agent_response: str,
        assumptions: list[str],
        caveats: list[str],
        metrics: dict[str, Any],
    ) -> str:
        payload = {
            "user_query": user_query,
            "agent_response": agent_response,
            "assumptions": assumptions,
            "caveats": caveats,
            "metrics": metrics,
            "created_at": datetime.now(timezone.utc),
        }
        result = await self._collection().insert_one(payload)
        return str(result.inserted_id)

    async def list_recent_chats(self, limit: int = 20) -> list[dict[str, Any]]:
        cursor = self._collection().find({}, {"metrics": 0}).sort("created_at", -1).limit(limit)
        rows: list[dict[str, Any]] = []
        async for row in cursor:
            row["id"] = str(row.pop("_id"))
            rows.append(row)
        return rows
