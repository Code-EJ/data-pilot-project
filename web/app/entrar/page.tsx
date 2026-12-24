import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "../../components/auth/auth-form";
import { AuthLoading } from "../../components/auth/auth-shell";

export const metadata: Metadata = { title: "Entrar" };

export default function LoginPage() {
  return (
    <Suspense fallback={<AuthLoading title="Entrar" />}>
      <AuthForm mode="login" />
    </Suspense>
  );
}
