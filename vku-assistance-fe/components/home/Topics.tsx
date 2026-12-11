import { CapIcon, DocIcon, FormIcon, ScaleIcon, SparkIcon, WalletIcon } from "../icons";
import { AskButton } from "./AskButton";
import { SectionTitle } from "./SectionTitle";

const TOPICS = [
  {
    icon: WalletIcon,
    title: "Tuition Fees",
    text: "Fees per credit, per semester and per program, including summer semesters and master's programs.",
    question: "How much is the tuition fee per credit this semester?",
    accent: "from-vku-red to-vku-orange",
  },
  {
    icon: ScaleIcon,
    title: "Academic Regulations",
    text: "Credits, course registration, academic warnings, study duration and grading scales.",
    question: "When does a student receive an academic warning?",
    accent: "from-vku-navy to-vku-red",
  },
  {
    icon: DocIcon,
    title: "Examinations",
    text: "End-of-course exams, absence rules, re-examination and how final scores are calculated.",
    question: "What happens if I miss an end-of-course exam?",
    accent: "from-vku-orange to-vku-red",
  },
  {
    icon: CapIcon,
    title: "Graduation",
    text: "Graduation projects and theses, foreign language and IT requirements, diplomas and certificates.",
    question: "What English level do I need to graduate?",
    accent: "from-vku-navy-dark to-vku-navy",
  },
  {
    icon: FormIcon,
    title: "Admissions",
    text: "Admission regulations for full-time and part-time undergraduate programs.",
    question: "What are the admission methods for full-time programs?",
    accent: "from-vku-red-dark to-vku-navy",
  },
  {
    icon: SparkIcon,
    title: "Online Learning",
    text: "Rules for online and blended courses and the use of information systems in teaching.",
    question: "How are online courses assessed?",
    accent: "from-vku-navy to-vku-orange",
  },
];

export function Topics() {
  return (
    <section id="topics" className="scroll-mt-32 bg-gray-50 py-20">
      <div className="mx-auto max-w-7xl px-4">
        <SectionTitle eyebrow="What can I ask?" title="Popular Topics" />
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {TOPICS.map(({ icon: Icon, title, text, question, accent }) => (
            <article
              key={title}
              className="group flex flex-col overflow-hidden rounded-xl bg-white shadow-sm ring-1 ring-gray-200 transition hover:-translate-y-1 hover:shadow-lg"
            >
              <div className={`flex h-32 items-center justify-center bg-gradient-to-br ${accent}`}>
                <Icon width={48} height={48} className="text-white/90" />
              </div>
              <div className="flex flex-1 flex-col p-5">
                <h3 className="text-lg font-bold text-vku-navy group-hover:text-vku-red">{title}</h3>
                <p className="mt-2 flex-1 text-sm leading-relaxed text-gray-600">{text}</p>
                <p className="mt-4 rounded-lg bg-gray-50 px-3 py-2 text-sm italic text-gray-500">“{question}”</p>
                <AskButton
                  question={question}
                  className="mt-4 w-fit text-sm font-semibold text-vku-red hover:underline"
                >
                  Ask this question →
                </AskButton>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
