import Link from "next/link";
import { MailIcon, PhoneIcon, PinIcon } from "./icons";
import { Logo } from "./Logo";

export function Footer() {
  return (
    <footer className="mt-auto bg-vku-navy-dark text-white/80">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 md:grid-cols-2 lg:grid-cols-4">
        <div className="lg:col-span-2">
          <Logo light />
          <p className="mt-4 max-w-md text-sm leading-relaxed">
            An AI assistant that answers student questions about academic regulations, academic affairs
            and tuition fees, using official university documents. Built as a Cloud Computing course
            project and deployed on AWS.
          </p>
        </div>

        <div>
          <h3 className="mb-4 border-l-4 border-vku-yellow pl-3 text-sm font-bold uppercase tracking-wide text-white">
            Contact the University
          </h3>
          <ul className="space-y-3 text-sm">
            <li className="flex gap-2">
              <PinIcon width={16} height={16} className="mt-0.5 shrink-0" />
              470 Tran Dai Nghia Street, Ngu Hanh Son Ward, Da Nang City
            </li>
            <li className="flex gap-2">
              <PhoneIcon width={16} height={16} className="mt-0.5 shrink-0" /> 0236.3.667.117
            </li>
            <li className="flex gap-2">
              <MailIcon width={16} height={16} className="mt-0.5 shrink-0" /> info@vku.udn.vn
            </li>
          </ul>
        </div>

        <div>
          <h3 className="mb-4 border-l-4 border-vku-yellow pl-3 text-sm font-bold uppercase tracking-wide text-white">
            Useful Links
          </h3>
          <ul className="space-y-2 text-sm">
            <li>
              <a href="https://vku.udn.vn" target="_blank" rel="noreferrer" className="hover:text-vku-yellow">
                Official VKU Website
              </a>
            </li>
            <li>
              <Link href="/#documents" className="hover:text-vku-yellow">
                Indexed Documents
              </Link>
            </li>
            <li>
              <Link href="/login" className="hover:text-vku-yellow">
                Log in
              </Link>
            </li>
            <li>
              <Link href="/register" className="hover:text-vku-yellow">
                Create an Account
              </Link>
            </li>
          </ul>
        </div>
      </div>

      <div className="border-t border-white/10">
        <div className="mx-auto flex max-w-7xl flex-col gap-1 px-4 py-4 text-xs text-white/60 md:flex-row md:justify-between">
          <span>© 2026 VKU Student Assistant · Cloud Computing course project.</span>
          <span>Not affiliated with the official website of VKU. Always verify important information with the university.</span>
        </div>
      </div>
    </footer>
  );
}
