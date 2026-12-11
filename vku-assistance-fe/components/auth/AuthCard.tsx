"use client";

import { useAuth } from "@/lib/auth";

export function AuthCard({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  const { mock } = useAuth();
  return (
    <section className="relative flex flex-1 items-center justify-center overflow-hidden bg-gradient-to-br from-vku-navy via-vku-navy-dark to-vku-red px-4 py-16">
      <div className="absolute -left-24 -top-24 h-96 w-96 rounded-full bg-white/5" />
      <div className="absolute -bottom-32 -right-20 h-96 w-96 rounded-full bg-vku-yellow/10" />
      <div className="relative w-full max-w-md rounded-2xl bg-white p-8 shadow-2xl">
        <div className="mb-6 h-1 w-16 rounded bg-vku-red" />
        <h1 className="text-2xl font-extrabold text-vku-navy">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-gray-500">{subtitle}</p>}
        {mock && (
          <p className="mt-4 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800 ring-1 ring-amber-200">
            Dev mode: Cognito is not configured, so sign-in is simulated in your browser.
          </p>
        )}
        <div className="mt-6">{children}</div>
        {footer && <div className="mt-6 border-t border-gray-100 pt-4 text-center text-sm text-gray-600">{footer}</div>}
      </div>
    </section>
  );
}

export function Field({
  label,
  hint,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-semibold text-gray-700">{label}</span>
      <input
        {...props}
        className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-vku-navy focus:ring-2 focus:ring-vku-navy/10"
      />
      {hint && <span className="mt-1 block text-xs text-gray-500">{hint}</span>}
    </label>
  );
}

export function SubmitButton({ loading, children }: { loading: boolean; children: React.ReactNode }) {
  return (
    <button
      type="submit"
      disabled={loading}
      className="w-full rounded-lg bg-vku-red py-2.5 font-semibold text-white transition hover:bg-vku-red-dark disabled:cursor-wait disabled:opacity-70"
    >
      {loading ? "Please wait…" : children}
    </button>
  );
}

export function FormError({ message }: { message: string | null }) {
  if (!message) return null;
  return <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-vku-red ring-1 ring-red-100">{message}</p>;
}

/** Email handed from register/login to the verify page (avoids URL search params). */
export const PENDING_EMAIL_KEY = "vku-pending-email";
