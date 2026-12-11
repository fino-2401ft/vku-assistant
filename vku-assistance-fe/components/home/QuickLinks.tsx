import { BookIcon, CalendarIcon, CapIcon, FormIcon, MonitorIcon, ScaleIcon, WalletIcon } from "../icons";
import { AskButton } from "./AskButton";

const LINKS = [
  { label: "Admission", icon: CapIcon, question: "What are the admission methods for full-time undergraduate programs?" },
  { label: "Academic Calendar", icon: CalendarIcon, question: "How many semesters are there in an academic year?" },
  { label: "Tuition Fees", icon: WalletIcon, question: "What is the tuition fee for the current semester?" },
  { label: "Regulations", icon: ScaleIcon, question: "What are the main academic regulations for undergraduates?" },
  { label: "Training System", icon: BookIcon, question: "How does the credit-based training system work?" },
  { label: "E-Learning", icon: MonitorIcon, question: "What are the regulations for online and blended learning?" },
  { label: "Graduation", icon: FormIcon, question: "What are the foreign language and IT graduation requirements?" },
];

export function QuickLinks() {
  return (
    <section className="relative z-10 mx-auto -mt-14 max-w-7xl px-4">
      <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl bg-gray-200 shadow-xl sm:grid-cols-4 lg:grid-cols-7">
        {LINKS.map(({ label, icon: Icon, question }) => (
          <AskButton
            key={label}
            question={question}
            className="group flex flex-col items-center gap-3 bg-white px-3 py-6 text-center transition hover:bg-vku-navy"
          >
            <span className="flex h-12 w-12 items-center justify-center rounded-full bg-vku-red/10 text-vku-red transition group-hover:bg-vku-yellow group-hover:text-vku-navy">
              <Icon />
            </span>
            <span className="text-sm font-semibold text-vku-navy group-hover:text-white">{label}</span>
          </AskButton>
        ))}
      </div>
    </section>
  );
}
