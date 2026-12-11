"use client";

import { useState } from "react";
import { REGULATIONS, TUITION_NOTICES } from "@/lib/documents";
import { openChat } from "@/lib/chat-events";
import { DocIcon } from "../icons";

const TABS = [
  {
    key: "regulations",
    label: "Regulations",
    items: REGULATIONS.map((title) => ({ title, meta: "Regulation" })),
  },
  {
    key: "tuition",
    label: "Tuition Fees",
    items: TUITION_NOTICES.map((n) => ({ title: n.title, meta: `Academic year ${n.year}` })),
  },
];

export function DocumentTabs() {
  const [active, setActive] = useState(TABS[0].key);
  const tab = TABS.find((t) => t.key === active)!;

  return (
    <div>
      <div className="flex border-b border-gray-200" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.key}
            role="tab"
            aria-selected={t.key === active}
            onClick={() => setActive(t.key)}
            className={`-mb-px border-b-2 px-5 py-3 text-sm font-bold uppercase tracking-wide transition ${
              t.key === active
                ? "border-vku-red text-vku-red"
                : "border-transparent text-gray-500 hover:text-vku-navy"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>
      <ul className="divide-y divide-gray-100" role="tabpanel">
        {tab.items.map((item) => (
          <li key={item.title + item.meta}>
            <button
              onClick={() => openChat(`Summarize the key points of "${item.title}" (${item.meta}).`)}
              className="group flex w-full items-center gap-4 py-3.5 text-left"
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-vku-navy/5 text-vku-navy group-hover:bg-vku-red group-hover:text-white">
                <DocIcon width={20} height={20} />
              </span>
              <span className="flex-1">
                <span className="block font-semibold text-gray-800 group-hover:text-vku-red">{item.title}</span>
                <span className="text-xs text-gray-500">{item.meta}</span>
              </span>
              <span className="hidden text-xs font-semibold text-vku-red opacity-0 transition group-hover:opacity-100 sm:block">
                Ask about this →
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
