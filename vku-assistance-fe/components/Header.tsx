"use client";

import Link from "next/link";
import { useState } from "react";
import { useAuth } from "@/lib/auth";
import { openChat } from "@/lib/chat-events";
import { ChevronIcon, CloseIcon, MenuIcon, UserIcon } from "./icons";
import { Logo } from "./Logo";

type NavItem = { label: string; href: string; children?: { label: string; href: string }[] };

const NAV: NavItem[] = [
  { label: "Home", href: "/" },
  {
    label: "Introduction",
    href: "/#about",
    children: [
      { label: "About the Assistant", href: "/#about" },
      { label: "How It Works", href: "/#how-it-works" },
    ],
  },
  {
    label: "Regulations",
    href: "/#documents",
    children: [
      { label: "Academic Regulations", href: "/#documents" },
      { label: "Examinations", href: "/#documents" },
      { label: "Graduation Requirements", href: "/#documents" },
    ],
  },
  { label: "Academic Affairs", href: "/#topics" },
  { label: "Tuition Fees", href: "/#documents" },
  { label: "Students", href: "/#topics" },
  {
    label: "Web Portal",
    href: "#",
    children: [{ label: "Official VKU Website", href: "https://vku.udn.vn" }],
  },
];

/** Internal routes use next/link; external URLs open in a new tab. */
function NavLink({
  href,
  children,
  className,
  onClick,
}: {
  href: string;
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
}) {
  if (href.startsWith("http")) {
    return (
      <a href={href} target="_blank" rel="noreferrer" className={className} onClick={onClick}>
        {children}
      </a>
    );
  }
  return (
    <Link href={href} className={className} onClick={onClick}>
      {children}
    </Link>
  );
}

export function Header() {
  const { user, loading, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-gray-200 bg-white/95 shadow-sm backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3">
        <Logo />

        <div className="hidden items-center gap-2 md:flex">
          {loading ? (
            <span className="h-9 w-40 animate-pulse rounded-full bg-gray-100" />
          ) : user ? (
            <>
              <span className="flex items-center gap-2 rounded-full bg-gray-100 px-3 py-1.5 text-sm text-gray-700">
                <UserIcon width={16} height={16} />
                {user.name || user.email}
              </span>
              <button
                onClick={() => logout()}
                className="rounded-full border border-gray-300 px-4 py-1.5 text-sm font-medium text-gray-700 hover:border-vku-red hover:text-vku-red"
              >
                Log out
              </button>
            </>
          ) : (
            <>
              <Link
                href="/login"
                className="rounded-full border border-vku-navy px-4 py-1.5 text-sm font-semibold text-vku-navy hover:bg-vku-navy hover:text-white"
              >
                Log in
              </Link>
              <Link
                href="/register"
                className="rounded-full bg-vku-red px-4 py-1.5 text-sm font-semibold text-white hover:bg-vku-red-dark"
              >
                Register
              </Link>
            </>
          )}
        </div>

        <button
          className="rounded-md p-2 text-vku-navy md:hidden"
          onClick={() => setMobileOpen((v) => !v)}
          aria-label="Toggle menu"
        >
          {mobileOpen ? <CloseIcon /> : <MenuIcon />}
        </button>
      </div>

      {/* Desktop navigation */}
      <nav className="hidden bg-vku-navy md:block">
        <ul className="mx-auto flex max-w-7xl items-center px-4">
          {NAV.map((item) => (
            <li key={item.label} className="group relative">
              <NavLink
                href={item.href}
                className="flex items-center gap-1 px-4 py-3 text-sm font-semibold uppercase tracking-wide text-white/90 transition group-hover:bg-vku-red group-hover:text-white"
              >
                {item.label}
                {item.children && <ChevronIcon width={14} height={14} />}
              </NavLink>
              {item.children && (
                <ul className="invisible absolute left-0 top-full min-w-56 translate-y-1 rounded-b-md border-t-2 border-vku-yellow bg-white py-2 opacity-0 shadow-lg transition group-hover:visible group-hover:translate-y-0 group-hover:opacity-100">
                  {item.children.map((c) => (
                    <li key={c.label}>
                      <NavLink
                        href={c.href}
                        className="block px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 hover:text-vku-red"
                      >
                        {c.label}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
          <li className="ml-auto">
            <button
              onClick={() => openChat()}
              className="my-1.5 rounded-full bg-vku-yellow px-4 py-1.5 text-sm font-bold text-vku-navy hover:brightness-95"
            >
              Ask the Assistant
            </button>
          </li>
        </ul>
      </nav>

      {/* Mobile navigation */}
      {mobileOpen && (
        <nav className="border-t border-gray-200 bg-white md:hidden">
          <ul className="px-4 py-2">
            {NAV.map((item) => (
              <li key={item.label}>
                <NavLink
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="block border-b border-gray-100 py-2.5 text-sm font-semibold text-vku-navy"
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
          <div className="flex gap-2 px-4 pb-4">
            {user ? (
              <button
                onClick={() => logout()}
                className="flex-1 rounded-full border border-gray-300 py-2 text-sm font-medium"
              >
                Log out ({user.name || user.email})
              </button>
            ) : (
              <>
                <Link href="/login" className="flex-1 rounded-full border border-vku-navy py-2 text-center text-sm font-semibold text-vku-navy">
                  Log in
                </Link>
                <Link href="/register" className="flex-1 rounded-full bg-vku-red py-2 text-center text-sm font-semibold text-white">
                  Register
                </Link>
              </>
            )}
          </div>
        </nav>
      )}
    </header>
  );
}
