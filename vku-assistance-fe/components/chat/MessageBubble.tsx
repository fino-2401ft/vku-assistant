"use client";

import type { ChatMessage } from "@/lib/api";
import { DocIcon, ThumbDownIcon, ThumbUpIcon } from "../icons";

export type UiMessage = ChatMessage & { pending?: boolean; error?: string };

function prettySource(file: string) {
  return file
    .replace(/\.md$/, "")
    .replace(/-normalized$/, "")
    .replace(/-/g, " ")
    .replace(/^\w/, (c) => c.toUpperCase());
}

export function MessageBubble({
  message: m,
  onFeedback,
}: {
  message: UiMessage;
  onFeedback: (id: string, value: "up" | "down") => void;
}) {
  if (m.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-vku-navy px-4 py-2.5 text-sm text-white shadow-sm">
          {m.content}
        </div>
      </div>
    );
  }

  const saved = !m.messageId.startsWith("tmp-");
  const waiting = m.pending && !m.content;

  return (
    <div className="flex gap-2">
      <span className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-vku-red text-[10px] font-extrabold text-white">
        VKU
      </span>
      <div className="max-w-[85%]">
        <div className="rounded-2xl rounded-tl-sm bg-white px-4 py-2.5 text-sm leading-relaxed text-gray-800 shadow-sm ring-1 ring-gray-200">
          {waiting ? (
            <span className="flex gap-1 py-1" aria-label="Assistant is typing">
              {[0, 1, 2].map((i) => (
                <span
                  key={i}
                  className="typing-dot h-2 w-2 rounded-full bg-gray-400"
                  style={{ animationDelay: `${i * 0.15}s` }}
                />
              ))}
            </span>
          ) : (
            <p className="whitespace-pre-wrap">
              {m.content}
              {m.pending && <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-gray-400 align-middle" />}
            </p>
          )}

          {m.truncated && <p className="mt-2 text-xs italic text-gray-400">(Answer was interrupted)</p>}
          {m.error && <p className="mt-2 text-xs font-medium text-vku-red">{m.error}</p>}

          {m.sources.length > 0 && !m.pending && (
            <div className="mt-3 border-t border-gray-100 pt-2">
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-gray-400">Sources</p>
              <ul className="space-y-1">
                {m.sources.map((s, i) => (
                  <li key={`${s.source}-${i}`} className="flex items-start gap-1.5 text-xs text-vku-navy">
                    <DocIcon width={14} height={14} className="mt-0.5 shrink-0 text-vku-red" />
                    <span>
                      <span className="font-medium">[{i + 1}] {prettySource(s.source)}</span>
                      {s.section && <span className="text-gray-500"> — {s.section}</span>}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {saved && !m.pending && !m.error && (
          <div className="mt-1 flex gap-1 pl-1">
            {(["up", "down"] as const).map((v) => {
              const Icon = v === "up" ? ThumbUpIcon : ThumbDownIcon;
              const active = m.feedback === v;
              return (
                <button
                  key={v}
                  onClick={() => onFeedback(m.messageId, v)}
                  className={`rounded p-1 transition ${
                    active ? "text-vku-red" : "text-gray-300 hover:text-gray-500"
                  }`}
                  aria-label={v === "up" ? "Helpful" : "Not helpful"}
                  aria-pressed={active}
                >
                  <Icon width={14} height={14} />
                </button>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
