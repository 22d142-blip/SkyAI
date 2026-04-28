from __future__ import annotations

from typing import Any

import httpx

from app.services.monday.mcp_client import MondayMCPClient


class MondayBoardRepository:
    """
    Adapter around monday MCP tool interface.

    Expected MCP tools exposed by the monday server:
    - monday_list_board_items(board_id, limit)
      or a generic tool that accepts board_id and returns item rows.
    """

    def __init__(
        self,
        mcp_client: MondayMCPClient,
        list_tool_name: str = "monday_list_board_items",
        integration_mode: str = "mcp",
        api_url: str = "https://api.monday.com/v2",
        api_token: str = "",
    ) -> None:
        self._mcp = mcp_client
        self._list_tool_name = list_tool_name
        self._integration_mode = integration_mode.lower()
        self._api_url = api_url
        self._api_token = api_token

    async def get_board_items(self, board_id: str, limit: int = 500) -> list[dict[str, Any]]:
        if self._integration_mode == "api":
            return await self._get_board_items_via_api(board_id=board_id, limit=limit)

        result = await self._mcp.call_tool(
            tool_name=self._list_tool_name,
            arguments={"board_id": board_id, "limit": limit},
        )
        rows = result.get("items", [])
        if not isinstance(rows, list):
            return []
        return rows

    async def _get_board_items_via_api(self, board_id: str, limit: int) -> list[dict[str, Any]]:
        if not self._api_token:
            raise RuntimeError("MONDAY_MCP_AUTH_TOKEN must be set when MONDAY_INTEGRATION_MODE=api.")

        query = """
        query ($boardIds: [ID!], $limit: Int!) {
          boards(ids: $boardIds) {
            columns {
              id
              title
            }
            items_page(limit: $limit) {
              items {
                id
                name
                column_values {
                  id
                  text
                  value
                }
              }
            }
          }
        }
        """
        payload = {"query": query, "variables": {"boardIds": [board_id], "limit": limit}}
        headers = {"Authorization": self._api_token, "Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(self._api_url, json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()

        if body.get("errors"):
            raise RuntimeError(f"Monday API error: {body['errors']}")

        boards = body.get("data", {}).get("boards", [])
        if not boards:
            return []

        board = boards[0]
        column_map = {column["id"]: column["title"] for column in board.get("columns", [])}

        rows: list[dict[str, Any]] = []
        for item in board.get("items_page", {}).get("items", []):
            row: dict[str, Any] = {"item_id": item.get("id"), "Item Name": item.get("name")}
            for column_value in item.get("column_values", []):
                column_id = column_value.get("id")
                title = column_map.get(column_id, column_id)
                row[title] = column_value.get("text")
                if column_id:
                    row[column_id] = column_value.get("text")

            if "Deal Name" not in row:
                row["Deal Name"] = item.get("name")
            if "Deal name masked" not in row:
                row["Deal name masked"] = item.get("name")

            rows.append(row)

        return rows
