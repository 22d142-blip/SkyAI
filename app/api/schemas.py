from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=3)


class ChatResponse(BaseModel):
    chat_id: str | None = None
    answer: str
    assumptions: list[str]
    caveats: list[str]
    metrics: dict


class ChatHistoryItem(BaseModel):
    id: str
    user_query: str
    agent_response: str
    assumptions: list[str]
    caveats: list[str]
    created_at: str
