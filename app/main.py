from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.api.schemas import ChatHistoryItem, ChatRequest, ChatResponse
from app.core.config import get_settings
from app.services.analytics.metrics_service import MetricsService
from app.services.chat.bi_agent import BusinessIntelligenceAgent
from app.services.chat.llm_narrator import LLMNarrator
from app.services.leadership.briefing_service import LeadershipBriefingService
from app.services.monday.board_repository import MondayBoardRepository
from app.services.monday.mcp_client import MondayMCPClient, MondayMCPError
from app.services.normalization.cleaners import DataNormalizer
from app.services.persistence.chat_history_repository import ChatHistoryRepository
from app.services.query.nlu_service import QueryUnderstandingService

settings = get_settings()

def _normalize_origin(origin: str) -> str:
    return origin.strip().rstrip("/")


extra_origins = [_normalize_origin(origin) for origin in settings.frontend_origins.split(",") if origin.strip()]
allowed_origins = list(
    {
        _normalize_origin(settings.frontend_origin),
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        *extra_origins,
    }
)

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_methods=["*"],
    allow_headers=["*"],
)


def _build_agent() -> BusinessIntelligenceAgent:
    if settings.monday_integration_mode == "mcp" and not settings.monday_mcp_url:
        raise HTTPException(status_code=500, detail="MONDAY_MCP_URL is not configured.")
    mcp = MondayMCPClient(settings.monday_mcp_url, settings.monday_mcp_auth_token)
    repo = MondayBoardRepository(
        mcp,
        list_tool_name=settings.monday_list_tool_name,
        integration_mode=settings.monday_integration_mode,
        api_url=settings.monday_api_url,
        api_token=settings.monday_mcp_auth_token,
    )
    return BusinessIntelligenceAgent(
        board_repository=repo,
        normalizer=DataNormalizer(),
        metrics_service=MetricsService(),
        query_service=QueryUnderstandingService(),
        leadership_service=LeadershipBriefingService(),
        llm_narrator=LLMNarrator(api_key=settings.openai_api_key, model=settings.llm_model),
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


def _build_chat_repository() -> ChatHistoryRepository:
    return ChatHistoryRepository(
        mongo_url=settings.mongodb_atlas_url,
        database_name=settings.mongodb_database_name,
        collection_name=settings.chat_history_collection_name,
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    try:
        agent = _build_agent()
        packet = await agent.answer(
            question=payload.question,
            deals_board_id=settings.deals_board_id,
            work_orders_board_id=settings.work_orders_board_id,
            limit=settings.max_items_per_board,
        )
        chat_id = None
        if settings.mongodb_atlas_url:
            try:
                chat_repo = _build_chat_repository()
                chat_id = await chat_repo.save_chat(
                    user_query=payload.question,
                    agent_response=packet.answer,
                    assumptions=packet.assumptions,
                    caveats=packet.caveats,
                    metrics=packet.metrics,
                )
            except Exception:
                # Do not block BI answers if persistence fails.
                chat_id = None
        return ChatResponse(
            chat_id=chat_id,
            answer=packet.answer,
            assumptions=packet.assumptions,
            caveats=packet.caveats,
            metrics=packet.metrics,
        )
    except MondayMCPError as exc:
        raise HTTPException(status_code=502, detail=f"Monday MCP failure: {exc}") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=f"Monday integration failure: {exc}") from exc


@app.get("/api/chats", response_model=list[ChatHistoryItem])
async def chats(limit: int = 20) -> list[ChatHistoryItem]:
    if not settings.mongodb_atlas_url:
        return []
    try:
        chat_repo = _build_chat_repository()
        rows = await chat_repo.list_recent_chats(limit=limit)
    except Exception:
        return []
    return [
        ChatHistoryItem(
            id=row["id"],
            user_query=row["user_query"],
            agent_response=row["agent_response"],
            assumptions=row.get("assumptions", []),
            caveats=row.get("caveats", []),
            created_at=row.get("created_at").isoformat() if row.get("created_at") else "",
        )
        for row in rows
    ]
