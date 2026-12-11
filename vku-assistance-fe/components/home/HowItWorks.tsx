import Link from "next/link";
import { SectionTitle } from "./SectionTitle";

const STEPS = [
  { title: "Create an account", text: "Register with your email and verify it with the code we send you." },
  { title: "Open the chat", text: "Click the red chat button in the bottom-right corner of any page." },
  { title: "Ask your question", text: "Type a question in English about regulations, academic affairs or tuition." },
  { title: "Read the answer & sources", text: "Get a concise answer with the official documents it is based on." },
  { title: "Come back anytime", text: "Your conversation is saved to your account — continue where you left off." },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="scroll-mt-32 bg-vku-navy py-20">
      <div className="mx-auto grid max-w-7xl gap-12 px-4 lg:grid-cols-[1fr_2fr]">
        <div>
          <SectionTitle eyebrow="How it works" title="How to get an answer?" light />
          <p className="text-white/75">
            Five simple steps from your question to an answer backed by official university documents.
          </p>
          <Link
            href="/register"
            className="mt-8 inline-block rounded-full bg-vku-yellow px-6 py-3 font-bold text-vku-navy hover:brightness-95"
          >
            Create a free account
          </Link>
        </div>
        <ol className="space-y-4">
          {STEPS.map((s, i) => (
            <li key={s.title} className="flex gap-5 rounded-xl bg-white/5 p-5 ring-1 ring-white/10">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-vku-red text-lg font-extrabold text-white">
                {i + 1}
              </span>
              <div>
                <h3 className="font-bold text-white">{s.title}</h3>
                <p className="mt-1 text-sm text-white/70">{s.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
