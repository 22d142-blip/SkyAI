import type { ChatHistoryItem, ChatResponse } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function askAgent(question: string): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question })
  });
  if (!response.ok) {
    const body = await response.json();
    throw new Error(body.detail ?? "Failed to query agent.");
  }
  return response.json();
}

export async function getChatHistory(): Promise<ChatHistoryItem[]> {
  const response = await fetch(`${API_BASE}/api/chats?limit=20`);
  if (!response.ok) {
    return [];
  }
  return response.json();
}
