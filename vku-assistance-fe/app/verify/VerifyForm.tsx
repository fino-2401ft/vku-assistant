"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useSyncExternalStore } from "react";
import { AuthCard, Field, FormError, PENDING_EMAIL_KEY, SubmitButton } from "@/components/auth/AuthCard";
import { authErrorMessage, useAuth } from "@/lib/auth";

const noopSubscribe = () => () => {};

export function VerifyForm() {
  const { confirm, resendCode } = useAuth();
  const router = useRouter();
  // Email handed over by the register/login page ("" during server rendering).
  const pendingEmail = useSyncExternalStore(
    noopSubscribe,
    () => sessionStorage.getItem(PENDING_EMAIL_KEY) ?? "",
    () => "",
  );
  const [typedEmail, setEmail] = useState<string | null>(null);
  const email = typedEmail ?? pendingEmail;
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await confirm(email.trim(), code.trim());
      sessionStorage.removeItem(PENDING_EMAIL_KEY);
      router.push("/login");
    } catch (err) {
      setError(authErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const onResend = async () => {
    setError(null);
    setInfo(null);
    try {
      await resendCode(email.trim());
      setInfo("A new code has been sent to your email.");
    } catch (err) {
      setError(authErrorMessage(err));
    }
  };

  return (
    <AuthCard
      title="Verify your email"
      subtitle="Enter the 6-digit code we sent to your email address."
      footer={
        <>
          Already verified?{" "}
          <Link href="/login" className="font-semibold text-vku-red hover:underline">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} className="space-y-4">
        <Field label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field
          label="Verification code"
          inputMode="numeric"
          autoComplete="one-time-code"
          required
          maxLength={6}
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
          placeholder="123456"
        />
        <FormError message={error} />
        {info && <p className="rounded-lg bg-green-50 px-3 py-2 text-sm text-green-700">{info}</p>}
        <SubmitButton loading={loading}>Verify</SubmitButton>
        <button
          type="button"
          onClick={onResend}
          disabled={!email}
          className="w-full text-sm font-semibold text-vku-navy hover:text-vku-red disabled:opacity-50"
        >
          Resend code
        </button>
      </form>
    </AuthCard>
  );
}
