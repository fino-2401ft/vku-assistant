import { REGULATIONS } from "@/lib/documents";
import { AskButton } from "./AskButton";
import { SectionTitle } from "./SectionTitle";

const STATS = [
  { value: "41", label: "Official documents indexed" },
  { value: String(REGULATIONS.length), label: "Regulations & procedures" },
  { value: "28", label: "Tuition fee notices (2021–2027)" },
  { value: "24/7", label: "Always available" },
];

export function AboutStats() {
  return (
    <section id="about" className="mx-auto max-w-7xl scroll-mt-32 px-4 py-20">
      <div className="grid items-center gap-12 lg:grid-cols-2">
        <div>
          <SectionTitle eyebrow="About the assistant" title="Your guide to studying at VKU" />
          <p className="leading-relaxed text-gray-600">
            VKU Student Assistant is a chatbot that reads the university&apos;s official documents — academic
            regulations, examination rules, graduation requirements and tuition fee notices — and answers
            your questions in plain English. Every answer cites the document it comes from, so you can
            always check the source.
          </p>
          <ul className="mt-6 space-y-3 text-gray-700">
            {[
              "Answers grounded in official documents (Retrieval-Augmented Generation)",
              "Your conversation is saved to your account",
              "Runs on AWS: EC2, S3, Cognito and DynamoDB",
            ].map((t) => (
              <li key={t} className="flex items-start gap-3">
                <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-vku-red" />
                {t}
              </li>
            ))}
          </ul>
          <AskButton className="mt-8 rounded-full bg-vku-navy px-6 py-3 font-semibold text-white hover:bg-vku-red">
            Try it now
          </AskButton>
        </div>

        <div className="grid grid-cols-2 gap-4">
          {STATS.map((s, i) => (
            <div
              key={s.label}
              className={`rounded-2xl p-6 shadow-sm ${
                i % 3 === 0 ? "bg-vku-navy text-white" : "border border-gray-200 bg-white text-vku-navy"
              }`}
            >
              <div className={`text-4xl font-extrabold ${i % 3 === 0 ? "text-vku-yellow" : "text-vku-red"}`}>
                {s.value}
              </div>
              <div className={`mt-2 text-sm ${i % 3 === 0 ? "text-white/80" : "text-gray-600"}`}>{s.label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
