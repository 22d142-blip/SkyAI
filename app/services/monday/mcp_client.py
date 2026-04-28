from __future__ import annotations

from typing import Any

import httpx


class MondayMCPError(RuntimeError):
    pass


class MondayMCPClient:
    def __init__(self, base_url: str, auth_token: str = "") -> None:
        self.base_url = base_url.rstrip("/")
        self.auth_token = auth_token

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "jsonrpc": "2.0",
            "id": "monday-bi-agent",
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(f"{self.base_url}/mcp", json=payload, headers=self._headers())
            response.raise_for_status()
            body = response.json()

        if "error" in body:
            raise MondayMCPError(f"MCP tool call failed: {body['error']}")
        return body.get("result", {})
