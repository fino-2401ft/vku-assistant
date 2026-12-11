"use client";

import { openChat } from "@/lib/chat-events";

export function AskButton({
  question,
  children,
  className,
}: {
  question?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <button type="button" onClick={() => openChat(question)} className={className}>
      {children}
    </button>
  );
}
