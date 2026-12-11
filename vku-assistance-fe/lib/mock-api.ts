/**
 * In-browser stand-in for the backend, used while the UI is developed without
 * the API / DynamoDB. History lives in localStorage; answers are placeholders.
 */
import type { ChatMessage, HistoryPage, StreamHandlers } from "./api";

const KEY = "vku-mock-history";
let counter = 0;

function load(): ChatMessage[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "[]") as ChatMessage[];
  } catch {
    return [];
  }
}

function save(messages: ChatMessage[]) {
  localStorage.setItem(KEY, JSON.stringify(messages));
}

function newId() {
  // Time-sortable like a ULID.
  return `${Date.now().toString(36).padStart(10, "0")}-${(counter++).toString(36)}`;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export async function mockFetchHistory(cursor?: string | null, limit = 30): Promise<HistoryPage> {
  await sleep(250);
  const all = load(); // chronological
  const end = cursor ? all.findIndex((m) => m.messageId === cursor) : all.length;
  const start = Math.max(0, end - limit);
  const page = all.slice(start, end).reverse(); // newest first
  return { messages: page, nextCursor: start > 0 ? all[start].messageId : null };
}

export async function mockSendFeedback(messageId: string, value: "up" | "down") {
  save(load().map((m) => (m.messageId === messageId ? { ...m, feedback: value } : m)));
}

export async function mockStreamChat(message: string, h: StreamHandlers, signal?: AbortSignal) {
  const now = () => new Date().toISOString();
  const userMsg: ChatMessage = { messageId: newId(), role: "user", content: message, createdAt: now(), sources: [] };
  save([...load(), userMsg]);
  h.onMeta?.({ userMessageId: userMsg.messageId });

  const started = Date.now();
  const sources = [{ source: "undergraduate-academic-regulations.md", section: "Mock section" }];
  const answer =
    `This is a demo answer (mock mode — the backend is not connected yet). ` +
    `You asked: "${message}". Once the RAG backend is running, VKU Assistant will answer ` +
    `from official university documents and cite them below [1].`;

  await sleep(600);
  let content = "";
  for (const word of answer.split(" ")) {
    if (signal?.aborted) return;
    await sleep(35);
    content += word + " ";
    h.onToken?.(word + " ");
  }

  const botMsg: ChatMessage = {
    messageId: newId(),
    role: "assistant",
    content: content.trim(),
    createdAt: now(),
    sources,
    latencyMs: Date.now() - started,
  };
  save([...load(), botMsg]);
  h.onSources?.(sources);
  h.onDone?.({ assistantMessageId: botMsg.messageId, latencyMs: botMsg.latencyMs ?? 0 });
}
