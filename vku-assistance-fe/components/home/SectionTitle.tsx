export function SectionTitle({
  eyebrow,
  title,
  light = false,
  center = false,
}: {
  eyebrow?: string;
  title: string;
  light?: boolean;
  center?: boolean;
}) {
  return (
    <div className={`mb-8 ${center ? "text-center" : ""}`}>
      {eyebrow && (
        <p className={`mb-2 text-sm font-bold uppercase tracking-widest ${light ? "text-vku-yellow" : "text-vku-red"}`}>
          {eyebrow}
        </p>
      )}
      <h2 className={`text-3xl font-extrabold ${light ? "text-white" : "text-vku-navy"}`}>{title}</h2>
      <div className={`mt-3 flex gap-1 ${center ? "justify-center" : ""}`}>
        <span className="h-1 w-12 rounded bg-vku-red" />
        <span className="h-1 w-4 rounded bg-vku-yellow" />
      </div>
    </div>
  );
}
