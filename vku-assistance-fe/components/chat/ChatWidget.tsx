"use client";

import Link from "next/link";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { ApiError, fetchHistory, sendFeedback, streamChat } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { OPEN_CHAT_EVENT } from "@/lib/chat-events";
import { ChatIcon, CloseIcon, SendIcon } from "../icons";
import { MessageBubble, type UiMessage } from "./MessageBubble";

const SUGGESTIONS = [
  "What is the tuition fee for the current semester?",
  "How many credits do I need to graduate?",
  "What are the English graduation requirements?",
  "What happens if I miss a final exam?",
];

const MAX_CHARS = 1000;

export function ChatWidget() {
  const { user, loading: authLoading, getToken } = useAuth();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // ---- open from anywhere (hero, topic cards, nav) ----
  useEffect(() => {
    const handler = (e: Event) => {
      const q = (e as CustomEvent<{ question?: string }>).detail?.question;
      setOpen(true);
      if (q) setInput(q);
      setTimeout(() => inputRef.current?.focus(), 50);
    };
    window.addEventListener(OPEN_CHAT_EVENT, handler);
    return () => window.removeEventListener(OPEN_CHAT_EVENT, handler);
  }, []);

  return (
    <>
      {/* Launcher */}
      <button
        onClick={() => setOpen((v) => !v)}
        className="fixed bottom-5 right-5 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-vku-red text-white shadow-xl ring-4 ring-white transition hover:scale-105 hover:bg-vku-red-dark"
        aria-label={open ? "Close chat" : "Open chat"}
      >
        {open ? <CloseIcon /> : <ChatIcon width={28} height={28} />}
      </button>

      {/* Panel */}
      <div
        className={`fixed bottom-24 right-5 z-50 flex h-[min(620px,calc(100vh-8rem))] w-[min(400px,calc(100vw-2.5rem))] origin-bottom-right flex-col overflow-hidden rounded-2xl bg-white shadow-2xl ring-1 ring-black/5 transition duration-200 ${
          open ? "scale-100 opacity-100" : "pointer-events-none scale-95 opacity-0"
        }`}
        role="dialog"
        aria-label="VKU Assistant chat"
        aria-hidden={!open}
      >
        {/* Header */}
        <div className="flex items-center gap-3 bg-gradient-to-r from-vku-navy to-vku-navy-dark px-4 py-3 text-white">
          <span className="flex h-10 w-10 items-center justify-center rounded-full bg-vku-red ring-2 ring-vku-yellow">
            <ChatIcon width={22} height={22} />
          </span>
          <div className="flex-1">
            <p className="font-bold leading-tight">VKU Assistant</p>
            <p className="flex items-center gap-1.5 text-xs text-white/70">
              <span className="h-2 w-2 rounded-full bg-green-400" /> Regulations · Academic affairs · Tuition
            </p>
          </div>
          <button onClick={() => setOpen(false)} className="rounded-md p-1 text-white/80 hover:bg-white/10" aria-label="Close chat">
            <CloseIcon width={20} height={20} />
          </button>
        </div>

        {authLoading ? (
          <div className="flex flex-1 items-center justify-center text-sm text-gray-400">Loading…</div>
        ) : !user ? (
          <LoggedOutView />
        ) : (
          // keyed by user: all conversation state resets on logout / account switch
          <ChatSession
            key={user.email}
            open={open}
            userName={user.name}
            getToken={getToken}
            input={input}
            setInput={setInput}
            inputRef={inputRef}
          />
        )}
      </div>
    </>
  );
}

type SessionProps = {
  open: boolean;
  userName?: string;
  getToken: () => Promise<string | null>;
  input: string;
  setInput: (v: string) => void;
  inputRef: React.RefObject<HTMLTextAreaElement | null>;
};

function ChatSession({ open, userName, getToken, input, setInput, inputRef }: SessionProps) {
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [historyState, setHistoryState] = useState<"idle" | "loading" | "loaded" | "error">("idle");
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [sending, setSending] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);

  const listRef = useRef<HTMLDivElement>(null);
  const scrollMode = useRef<{ kind: "bottom" } | { kind: "keep"; prevHeight: number } | null>(null);
  const tempId = useRef(0);

  // ---- load the latest history the first time the popup opens ----
  useEffect(() => {
    if (!open || historyState !== "idle") return;
    (async () => {
      setHistoryState("loading");
      try {
        const page = await fetchHistory(await getToken());
        scrollMode.current = { kind: "bottom" };
        setMessages(page.messages.slice().reverse());
        setNextCursor(page.nextCursor);
        setHistoryState("loaded");
      } catch (err) {
        setBanner(err instanceof ApiError ? err.message : "Could not load your conversation.");
        setHistoryState("error");
      }
    })();
  }, [open, historyState, getToken]);

  // ---- scroll management ----
  useLayoutEffect(() => {
    const el = listRef.current;
    const mode = scrollMode.current;
    if (!el || !mode) return;
    if (mode.kind === "bottom") el.scrollTop = el.scrollHeight;
    else el.scrollTop = el.scrollHeight - mode.prevHeight;
    scrollMode.current = null;
  }, [messages]);

  const nearBottom = () => {
    const el = listRef.current;
    return !el || el.scrollHeight - el.scrollTop - el.clientHeight < 80;
  };

  const loadOlder = useCallback(async () => {
    if (!nextCursor || loadingOlder) return;
    setLoadingOlder(true);
    try {
      const page = await fetchHistory(await getToken(), nextCursor);
      scrollMode.current = { kind: "keep", prevHeight: listRef.current?.scrollHeight ?? 0 };
      setMessages((m) => [...page.messages.slice().reverse(), ...m]);
      setNextCursor(page.nextCursor);
    } catch {
      setBanner("Could not load older messages.");
    } finally {
      setLoadingOlder(false);
    }
  }, [nextCursor, loadingOlder, getToken]);

  const onScroll = () => {
    if (listRef.current && listRef.current.scrollTop < 40) void loadOlder();
  };

  // ---- send a message and stream the answer ----
  const send = async (text: string) => {
    const message = text.trim();
    if (!message || sending) return;
    setInput("");
    setBanner(null);
    setSending(true);

    const userId = `tmp-u-${++tempId.current}`;
    const botId = `tmp-a-${tempId.current}`;
    const update = (id: string, patch: Partial<UiMessage> | ((m: UiMessage) => Partial<UiMessage>)) =>
      setMessages((list) =>
        list.map((m) => (m.messageId === id ? { ...m, ...(typeof patch === "function" ? patch(m) : patch) } : m)),
      );

    scrollMode.current = { kind: "bottom" };
    setMessages((m) => [
      ...m,
      { messageId: userId, role: "user", content: message, createdAt: "", sources: [] },
      { messageId: botId, role: "assistant", content: "", createdAt: "", sources: [], pending: true },
    ]);

    let currentBotId = botId;
    try {
      await streamChat(await getToken(), message, {
        onMeta: ({ userMessageId }) => update(userId, { messageId: userMessageId }),
        onToken: (t) => {
          if (nearBottom()) scrollMode.current = { kind: "bottom" };
          update(currentBotId, (m) => ({ content: m.content + t }));
        },
        onSources: (sources) => update(currentBotId, { sources }),
        onDone: ({ assistantMessageId }) => {
          update(currentBotId, { messageId: assistantMessageId, pending: false });
          currentBotId = assistantMessageId;
        },
        onError: (msg) => update(currentBotId, { pending: false, error: msg }),
      });
      update(currentBotId, { pending: false });
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Connection lost. Please try again.";
      update(currentBotId, { pending: false, error: msg });
    } finally {
      setSending(false);
      inputRef.current?.focus();
    }
  };

  const onFeedback = async (id: string, value: "up" | "down") => {
    setMessages((list) => list.map((m) => (m.messageId === id ? { ...m, feedback: value } : m)));
    try {
      await sendFeedback(await getToken(), id, value);
    } catch {
      /* feedback is best-effort */
    }
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void send(input);
    }
  };

  return (
    <>
      <div ref={listRef} onScroll={onScroll} className="flex-1 space-y-4 overflow-y-auto bg-gray-50 px-4 py-4">
        {loadingOlder && <p className="text-center text-xs text-gray-400">Loading older messages…</p>}
        {!nextCursor && historyState === "loaded" && messages.length > 0 && (
          <p className="text-center text-xs text-gray-400">Beginning of your conversation</p>
        )}
        {historyState === "loading" && <p className="text-center text-sm text-gray-400">Loading your conversation…</p>}

        {historyState === "loaded" && messages.length === 0 && (
          <Welcome name={userName} onPick={(q) => void send(q)} />
        )}

        {messages.map((m) => (
          <MessageBubble key={m.messageId} message={m} onFeedback={onFeedback} />
        ))}
      </div>

      {banner && (
        <div className="flex items-center justify-between gap-2 bg-red-50 px-4 py-2 text-xs text-vku-red">
          <span>{banner}</span>
          {historyState === "error" && (
            <button className="font-semibold underline" onClick={() => setHistoryState("idle")}>
              Retry
            </button>
          )}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void send(input);
        }}
        className="border-t border-gray-200 bg-white p-3"
      >
        <div className="flex items-end gap-2 rounded-xl border border-gray-300 px-3 py-2 focus-within:border-vku-navy focus-within:ring-2 focus-within:ring-vku-navy/10">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value.slice(0, MAX_CHARS))}
            onKeyDown={onKeyDown}
            rows={1}
            placeholder="Ask about regulations, academics or tuition…"
            className="max-h-32 flex-1 resize-none bg-transparent py-1 text-sm outline-none [field-sizing:content]"
            disabled={historyState !== "loaded"}
          />
          <button
            type="submit"
            disabled={!input.trim() || sending || historyState !== "loaded"}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-vku-red text-white transition hover:bg-vku-red-dark disabled:cursor-not-allowed disabled:bg-gray-300"
            aria-label="Send"
          >
            <SendIcon width={18} height={18} />
          </button>
        </div>
        <p className="mt-1.5 text-center text-[11px] text-gray-400">
          Answers may be inaccurate. Always check the cited documents.
        </p>
      </form>
    </>
  );
}

function Welcome({ name, onPick }: { name?: string; onPick: (q: string) => void }) {
  return (
    <div className="py-2">
      <div className="rounded-2xl rounded-tl-sm bg-white p-4 text-sm text-gray-700 shadow-sm ring-1 ring-gray-200">
        <p className="font-semibold text-vku-navy">Hi{name ? ` ${name}` : ""}! 👋</p>
        <p className="mt-1">
          I&apos;m VKU Assistant. Ask me about academic regulations, academic affairs or tuition fees. I&apos;ll
          answer using official university documents.
        </p>
      </div>
      <p className="mb-2 mt-4 text-xs font-semibold uppercase tracking-wide text-gray-400">Try asking</p>
      <div className="flex flex-col gap-2">
        {SUGGESTIONS.map((q) => (
          <button
            key={q}
            onClick={() => onPick(q)}
            className="rounded-xl border border-vku-navy/20 bg-white px-3 py-2 text-left text-sm text-vku-navy transition hover:border-vku-red hover:text-vku-red"
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}

function LoggedOutView() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4 bg-gray-50 p-8 text-center">
      <span className="flex h-16 w-16 items-center justify-center rounded-full bg-vku-red/10 text-vku-red">
        <ChatIcon width={32} height={32} />
      </span>
      <div>
        <p className="font-bold text-vku-navy">Log in to chat with VKU Assistant</p>
        <p className="mt-1 text-sm text-gray-500">Your conversation is saved to your account so you can continue anytime.</p>
      </div>
      <div className="flex w-full gap-2">
        <Link href="/login" className="flex-1 rounded-full border border-vku-navy py-2 text-sm font-semibold text-vku-navy hover:bg-vku-navy hover:text-white">
          Log in
        </Link>
        <Link href="/register" className="flex-1 rounded-full bg-vku-red py-2 text-sm font-semibold text-white hover:bg-vku-red-dark">
          Register
        </Link>
      </div>
    </div>
  );
}
