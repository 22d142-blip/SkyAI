import { FormEvent, useEffect, useState } from "react";
import { askAgent, getChatHistory } from "./api";
import type { ChatHistoryItem, ChatResponse } from "./types";

const SUGGESTIONS = [
  "How's our pipeline for renewables this quarter?",
  "Which sector has highest weighted pipeline risk?",
  "Give me a leadership update for this week.",
  "What are our top receivables concerns right now?"
];

type Message = {
  id: string;
  type: 'user' | 'agent';
  content: string;
  assumptions?: string[];
  caveats?: string[];
  metrics?: Record<string, unknown>;
  timestamp: Date;
};

export function App() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [history, setHistory] = useState<ChatHistoryItem[]>([]);
  const [hoveredMessageId, setHoveredMessageId] = useState<string | null>(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  useEffect(() => {
    void refreshHistory();
  }, []);

  async function refreshHistory() {
    const rows = await getChatHistory();
    setHistory(rows);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    setError(null);

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: question.trim(),
      timestamp: new Date()
    };
    setMessages(prev => [...prev, userMessage]);

    try {
      const payload = await askAgent(question.trim());
      const agentMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'agent',
        content: payload.answer,
        assumptions: payload.assumptions,
        caveats: payload.caveats,
        metrics: payload.metrics,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, agentMessage]);
      setQuestion("");
      await refreshHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error.");
    } finally {
      setLoading(false);
    }
  }

  function copyToClipboard(text: string) {
    navigator.clipboard.writeText(text);
  }

  function startNewChat() {
    setMessages([]);
    setQuestion("");
  }

  const isFirstMessage = messages.length === 0;

  return (
    <div className="app">
      <aside className={`sidebar ${sidebarCollapsed ? "collapsed" : ""}`}>
        <div className="sidebar-top">
          <button
            className="circle-menu-btn"
            aria-label="toggle sidebar"
            onClick={() => setSidebarCollapsed((prev) => !prev)}
          >
            ☰
          </button>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section">
            <button className="nav-item" onClick={startNewChat}>
              {sidebarCollapsed ? "✎" : "✎ New chat"}
            </button>
            <button className="nav-item">
              {sidebarCollapsed ? "☆" : "☆ My stuff"}
            </button>
          </div>

          <div className="nav-section">
            <h3 className="nav-title">Chats</h3>
            <div className="chat-list">
              {history.length === 0 ? (
                <p className="empty-chat">No history yet</p>
              ) : (
                history.map((item) => (
                  <button
                    key={item.id}
                    className="chat-item"
                    onClick={() => {
                      setMessages([
                        {
                          id: item.id + '-user',
                          type: 'user',
                          content: item.user_query,
                          timestamp: new Date(item.created_at)
                        },
                        {
                          id: item.id + '-agent',
                          type: 'agent',
                          content: item.agent_response,
                          assumptions: item.assumptions,
                          caveats: item.caveats,
                          timestamp: new Date(item.created_at)
                        }
                      ]);
                    }}
                  >
                    <span className="chat-item-text">{item.user_query}</span>
                  </button>
                ))
              )}
            </div>
          </div>
        </nav>

        <div className="sidebar-footer">
          <button className="footer-btn">⚙ Settings & help</button>
        </div>
      </aside>

      <main className="main">
        <header className="main-top">
          <h2>SKY AI</h2>
          <div className="top-actions">⋮</div>
        </header>

        {isFirstMessage ? (
          <div className="welcome chat-view">
            <div className="welcome-row">
              <div className="agent-icon big">✦</div>
              <div className="agent-content">
                <div className="message-text plain">Hello! I'm SKY AI.</div>
              </div>
            </div>
            <div className="suggestions-inline">
              {SUGGESTIONS.map((item) => (
                <button key={item} className="suggestion-chip" onClick={() => setQuestion(item)}>
                  {item}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="chat-view">
            <div className="messages">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={`message-group ${message.type}`}
                  onMouseEnter={() => setHoveredMessageId(message.id)}
                  onMouseLeave={() => setHoveredMessageId(null)}
                >
                  {message.type === 'user' && (
                    <div className="user-message">
                      <div className="message-text">{message.content}</div>
                    </div>
                  )}
                  {message.type === 'agent' && (
                    <div className="agent-message">
                      <div className="agent-icon">✦</div>
                      <div className="agent-content">
                        <div className="message-text plain">{message.content}</div>
                        {message.assumptions && message.assumptions.length > 0 && (
                          <div className="structured-section">
                            <h4>Assumptions</h4>
                            <ul>
                              {message.assumptions.map((item, idx) => (
                                <li key={idx}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {message.caveats && message.caveats.length > 0 && (
                          <div className="structured-section">
                            <h4>Data Caveats</h4>
                            <ul>
                              {message.caveats.map((item, idx) => (
                                <li key={idx}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {message.metrics && (
                          <div className="structured-section">
                            <h4>Latest Metrics</h4>
                            <pre>{JSON.stringify(message.metrics, null, 2)}</pre>
                          </div>
                        )}
                        {hoveredMessageId === message.id && (
                          <div className="message-actions">
                            <button className="action-btn" title="Thumbs up">👍</button>
                            <button className="action-btn" title="Thumbs down">👎</button>
                            <button className="action-btn" title="Refresh">🔄</button>
                            <button
                              className="action-btn"
                              title="Copy"
                              onClick={() => copyToClipboard(message.content)}
                            >
                              📋
                            </button>
                            <button className="action-btn" title="More">⋮</button>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))}
              {loading && (
                <div className="message-group agent">
                  <div className="agent-message">
                    <div className="agent-icon">✦</div>
                    <div className="agent-content">
                      <div className="loading-dots">
                        <span></span>
                        <span></span>
                        <span></span>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        <form className="input-section" onSubmit={onSubmit}>
          {error && <div className="error">{error}</div>}
          <div className="input-wrapper">
            <button type="button" className="input-btn" title="Add">＋</button>
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Enter a prompt for SKY AI"
              rows={isFirstMessage ? 3 : 2}
            />
            <div className="input-right">
              <button type="submit" disabled={loading} className="send-btn">
                {loading ? "..." : "➤"}
              </button>
            </div>
          </div>
          <p className="input-note">
            Gemini is AI and can make mistakes.
          </p>
        </form>
      </main>
    </div>
  );
}
