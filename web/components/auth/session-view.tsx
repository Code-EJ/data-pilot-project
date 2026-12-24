"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { authApi, AuthApiError, type PublicAccount } from "../../lib/api/auth";
import { AuthShell } from "./auth-shell";

type View =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; account: PublicAccount };

export function SessionView() {
  const router = useRouter();
  const [view, setView] = useState<View>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [signingOut, setSigningOut] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const errorRef = useRef<HTMLParagraphElement>(null);
  const signoutGuard = useRef(false);
  const logoutController = useRef<AbortController | null>(null);

  useEffect(() => {
    headingRef.current?.focus();
    const revalidate = () => {
      if (signoutGuard.current) return;
      setView({ kind: "loading" });
      setAttempt((previous) => previous + 1);
    };
    const onShow = (event: PageTransitionEvent) => { if (event.persisted) revalidate(); };
    const onVisibility = () => { if (document.visibilityState === "visible") revalidate(); };
    window.addEventListener("pageshow", onShow);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      logoutController.current?.abort();
      window.removeEventListener("pageshow", onShow);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    authApi.me(controller.signal).then((account) => {
      if (!controller.signal.aborted) setView({ kind: "ready", account });
    }).catch((error: unknown) => {
      if (controller.signal.aborted) return;
      if (error instanceof AuthApiError && error.status === 401) {
        router.replace("/entrar?sessao=expirada");
        return;
      }
      setView({
        kind: "error",
        message: error instanceof AuthApiError ? error.message : "Não foi possível carregar sua sessão. Tente novamente.",
      });
    });
    return () => controller.abort();
  }, [attempt, router]);

  useEffect(() => {
    if (view.kind === "error" || logoutError) errorRef.current?.focus();
  }, [view.kind, logoutError]);

  function retry() {
    setView({ kind: "loading" });
    setAttempt((previous) => previous + 1);
  }

  async function logout() {
    if (signoutGuard.current) return;
    signoutGuard.current = true;
    setSigningOut(true);
    setLogoutError(null);
    const controller = new AbortController();
    logoutController.current = controller;
    try {
      await authApi.logout(controller.signal);
      if (controller.signal.aborted) return;
      setView({ kind: "loading" });
      router.replace("/entrar");
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error instanceof AuthApiError && error.status === 401) {
        setView({ kind: "loading" });
        router.replace("/entrar?sessao=expirada");
      } else {
        setLogoutError("Não foi possível encerrar a sessão. Verifique a conexão e tente novamente.");
        setSigningOut(false);
        signoutGuard.current = false;
      }
    }
  }

  return (
    <AuthShell title="Suas empresas" description="Sua conta no Trama." headingRef={headingRef}>
      {view.kind === "loading" && (
        <div className="loading-state" role="status"><span className="spinner" aria-hidden="true" /> {signingOut ? "Saindo…" : "Verificando sessão…"}</div>
      )}
      {view.kind === "error" && (
        <div className="session-actions">
          <p ref={errorRef} className="notice notice-error" role="alert" tabIndex={-1}>{view.message}</p>
          <button className="button button-primary" type="button" onClick={retry}>Tentar novamente</button>
          <p className="auth-navigation"><Link href="/entrar">Voltar para entrar</Link></p>
        </div>
      )}
      {view.kind === "ready" && (
        <>
          <p className="notice notice-success form-notice" role="status">Sessão ativa.</p>
          <dl className="session-identity">
            <div><dt>Nome</dt><dd>{view.account.name}</dd></div>
            <div><dt>E-mail</dt><dd>{view.account.email}</dd></div>
          </dl>
          <p className="notice notice-neutral">A seleção de empresas estará disponível após a integração deste módulo.</p>
          <div className="session-actions">
            {logoutError && <p ref={errorRef} className="notice notice-error" role="alert" tabIndex={-1}>{logoutError}</p>}
            <button className="button button-secondary" type="button" disabled={signingOut} onClick={logout}>
              {signingOut && <span className="spinner" aria-hidden="true" />}
              {signingOut ? "Saindo…" : "Sair"}
            </button>
          </div>
        </>
      )}
    </AuthShell>
  );
}
