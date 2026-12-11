import type { Metadata } from "next";
import { VerifyForm } from "./VerifyForm";

export const metadata: Metadata = { title: "Verify email · VKU Student Assistant" };

export default function VerifyPage() {
  return <VerifyForm />;
}
