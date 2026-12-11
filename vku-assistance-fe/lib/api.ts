import { API_MOCK, API_URL } from "./config";
import { mockFetchHistory, mockSendFeedback, mockStreamChat } from "./mock-api";

export type Source = { source: string; section: string };

export type ChatMessage = {
  messageId: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  sources: Source[];
  latencyMs?: number | null;
  truncated?: boolean;
  feedback?: "up" | "down" | null;
};

export type HistoryPage = { messages: ChatMessage[]; nextCursor: string | null };

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

function authHeaders(token: string | null): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

function errorFor(status: number): ApiError {
  const messages: Record<number, string> = {
    401: "Your session has expired. Please log in again.",
    422: "Your message could not be sent. Please shorten it and try again.",
    429: "You are sending messages too quickly. Please wait a moment.",
  };
  return new ApiError(status, messages[status] ?? "The assistant is unavailable. Please try again later.");
}

/** Messages newest first. Pass `nextCursor` to load older ones. */
export async function fetchHistory(token: string | null, cursor?: string | null, limit = 30): Promise<HistoryPage> {
  if (API_MOCK) return mockFetchHistory(cursor, limit);
  const params = new URLSearchParams({ limit: String(limit) });
  if (cursor) params.set("cursor", cursor);
  const res = await fetch(`${API_URL}/api/history?${params}`, { headers: authHeaders(token) });
  if (!res.ok) throw errorFor(res.status);
  return res.json();
}

export async function sendFeedback(token: string | null, messageId: string, value: "up" | "down") {
  if (API_MOCK) return mockSendFeedback(messageId, value);
  const res = await fetch(`${API_URL}/api/history/${encodeURIComponent(messageId)}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders(token) },
    body: JSON.stringify({ value }),
  });
  if (!res.ok) throw errorFor(res.status);
}

export type StreamHandlers = {
  onMeta?: (d: { userMessageId: string }) => void;
  onToken?: (t: string) => void;
  onSources?: (s: Source[]) => void;
  onDone?: (d: { assistantMessageId: string; latencyMs: number }) => void;
  onError?: (message: string) => void;
};

/** POST /api/chat and parse the Server-Sent Events stream. */
export async function streamChat(
  token: string | null,
  message: string,
  handlers: StreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  if (API_MOCK) return mockStreamChat(message, handlers, signal);
  const res = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream", ...authHeaders(token) },
    body: JSON.stringify({ message }),
    signal,
  });
  if (!res.ok || !res.body) throw errorFor(res.status);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  const dispatch = (block: string) => {
    let event = "message";
    const data: string[] = [];
    for (const line of block.split("\n")) {
      if (line.startsWith(":")) continue; // keep-alive comment
      if (line.startsWith("event:")) event = line.slice(6).trim();
      else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
    }
    if (!data.length) return;
    const payload = JSON.parse(data.join("\n"));
    if (event === "meta") handlers.onMeta?.(payload);
    else if (event === "token") handlers.onToken?.(payload.t);
    else if (event === "sources") handlers.onSources?.(payload.sources);
    else if (event === "done") handlers.onDone?.(payload);
    else if (event === "error") handlers.onError?.(payload.message);
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let idx;
    while ((idx = buffer.indexOf("\n\n")) !== -1) {
      dispatch(buffer.slice(0, idx));
      buffer = buffer.slice(idx + 2);
    }
  }
  if (buffer.trim()) dispatch(buffer);
}
