import Link from "next/link";

/** Project logo (own mark, not the official university logo). */
export function Logo({ light = false }: { light?: boolean }) {
  return (
    <Link href="/" className="flex items-center gap-3" aria-label="VKU Student Assistant – Home">
      <svg width="46" height="46" viewBox="0 0 48 48" aria-hidden>
        <path d="M24 2 44 10v14c0 11-8.5 19.5-20 22C12.5 43.5 4 35 4 24V10L24 2Z" fill="#223b73" />
        <path d="M24 7 39 13v11c0 8.5-6.3 15-15 17-8.7-2-15-8.5-15-17V13l15-6Z" fill="#c42032" />
        <path d="M14 30h20" stroke="#ffd012" strokeWidth="2.5" strokeLinecap="round" />
        <text x="24" y="26" textAnchor="middle" fontSize="11" fontWeight="800" fill="#fff" fontFamily="Arial">
          VKU
        </text>
      </svg>
      <span className="leading-tight">
        <span className={`block text-lg font-extrabold tracking-tight ${light ? "text-white" : "text-vku-navy"}`}>
          VKU <span className="text-vku-red">Student Assistant</span>
        </span>
        <span className={`block text-xs ${light ? "text-white/70" : "text-gray-500"}`}>
          Regulations · Academic Affairs · Tuition Fees
        </span>
      </span>
    </Link>
  );
}
