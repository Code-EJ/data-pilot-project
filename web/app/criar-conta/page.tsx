import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "../../components/auth/auth-form";
import { AuthLoading } from "../../components/auth/auth-shell";

export const metadata: Metadata = { title: "Criar conta" };

export default function RegisterPage() {
  return (
    <Suspense fallback={<AuthLoading title="Criar conta" />}>
      <AuthForm mode="register" />
    </Suspense>
  );
}
