export type ChatResponse = {
  chat_id: string | null;
  answer: string;
  assumptions: string[];
  caveats: string[];
  metrics: Record<string, unknown>;
};

export type ChatHistoryItem = {
  id: string;
  user_query: string;
  agent_response: string;
  assumptions: string[];
  caveats: string[];
  created_at: string;
};
