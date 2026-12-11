import { AskButton } from "./AskButton";
import { DocumentTabs } from "./DocumentTabs";
import { SectionTitle } from "./SectionTitle";

export function Documents() {
  return (
    <section id="documents" className="mx-auto max-w-7xl scroll-mt-32 px-4 py-20">
      <div className="grid gap-12 lg:grid-cols-[2fr_1fr]">
        <div>
          <SectionTitle eyebrow="Knowledge base" title="Indexed Documents" />
          <DocumentTabs />
        </div>
        <aside className="h-fit rounded-2xl bg-gradient-to-br from-vku-red to-vku-red-dark p-8 text-white shadow-lg lg:mt-24">
          <h3 className="text-2xl font-extrabold">Can&apos;t find what you need?</h3>
          <p className="mt-3 text-white/85">
            Ask the assistant in your own words. It searches all indexed documents and shows you where the
            answer comes from.
          </p>
          <AskButton className="mt-6 rounded-full bg-white px-5 py-2.5 font-bold text-vku-red hover:bg-vku-yellow hover:text-vku-navy">
            Open the chat
          </AskButton>
          <p className="mt-6 border-t border-white/20 pt-4 text-xs text-white/70">
            For official decisions, always confirm with the Office of Academic Affairs.
          </p>
        </aside>
      </div>
    </section>
  );
}
