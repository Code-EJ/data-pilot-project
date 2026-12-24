"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { AuthApiError, authApi } from "../../lib/api/auth";
import { AuthShell } from "./auth-shell";

type Mode = "login" | "register";
type Values = { name: string; email: string; password: string; confirmation: string };
type Field = keyof Values;
type FieldErrors = Partial<Record<Field, string>>;
type FocusTarget = Field | "notice";
const emptyValues: Values = { name: "", email: "", password: "", confirmation: "" };
const fieldOrder: Field[] = ["name", "email", "password", "confirmation"];

function validate(values: Values, mode: Mode): FieldErrors {
  const errors: FieldErrors = {};
  const nameLength = [...values.name.trim()].length;
  const email = values.email.trim();
  if (mode === "register" && (nameLength < 1 || nameLength > 120)) {
    errors.name = "Informe seu nome (até 120 caracteres).";
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/u.test(email) || [...email].length > 254) {
    errors.email = "Informe um e-mail válido.";
  }
  if (!values.password.length) {
    errors.password = "Informe sua senha.";
  } else if (mode === "register" && [...values.password].length < 8) {
    errors.password = "A senha precisa ter ao menos 8 caracteres.";
  } else if (values.password.includes("\0")) {
    errors.password = "A senha contém um caractere inválido.";
  } else if (new TextEncoder().encode(values.password).length > 72) {
    errors.password = "A senha deve ter até 72 bytes (acentos e emojis ocupam mais espaço).";
  }
  if (mode === "register" && (!values.confirmation || values.confirmation !== values.password)) {
    errors.confirmation = "As senhas não coincidem.";
  }
  return errors;
}

function EyeIcon({ visible }: { visible: boolean }) {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      <path d="M2 12s3.6-6 10-6 10 6 10 6-3.6 6-10 6-10-6-10-6Z" />
      <circle cx="12" cy="12" r="2.5" />
      {visible && <path d="m3 3 18 18" />}
    </svg>
  );
}

function FieldControl({ field, label, placeholder, value, onChange, error, hint, autoComplete, type = "text", disabled }: {
  field: Field; label: string; placeholder?: string; value: string;
  onChange: (value: string) => void; error?: string; hint?: string;
  autoComplete: string; type?: "text" | "email" | "password"; disabled: boolean;
}) {
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";
  const forceHidden = !value || disabled;
  const showing = visible && !forceHidden;
  useEffect(() => { if (forceHidden) setVisible(false); }, [forceHidden]);
  const describedBy = [hint ? `${field}-hint` : "", error ? `${field}-error` : ""].filter(Boolean).join(" ");
  const input = (
    <input
      id={field}
      name={field}
      type={isPassword && showing ? "text" : type}
      autoComplete={autoComplete}
      autoCapitalize={field === "email" || isPassword ? "none" : "words"}
      spellCheck={field === "name"}
      placeholder={placeholder}
      value={value}
      disabled={disabled}
      required
      aria-invalid={Boolean(error)}
      aria-describedby={describedBy || undefined}
      onChange={(event) => onChange(event.currentTarget.value)}
    />
  );
  return (
    <div className="field">
      <label htmlFor={field}>{label}</label>
      {isPassword ? (
        <div className="password-control">
          {input}
          <button
            type="button"
            className="password-toggle"
            aria-label={`${showing ? "Ocultar" : "Mostrar"} ${field === "confirmation" ? "confirmação da senha" : "senha"}`}
            aria-pressed={showing}
            aria-controls={field}
            disabled={disabled}
            onClick={() => setVisible(!showing)}
          >
            <EyeIcon visible={showing} />
          </button>
        </div>
      ) : input}
      {hint && <p className="field-hint" id={`${field}-hint`}>{hint}</p>}
      {error && <p className="field-error" id={`${field}-error`}>{error}</p>}
    </div>
  );
}

export function AuthForm({ mode }: { mode: Mode }) {
  const registration = mode === "register";
  const router = useRouter();
  const query = useSearchParams();
  const [values, setValues] = useState<Values>(emptyValues);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [notice, setNotice] = useState<string | null>(null);
  const [showInitialNotice, setShowInitialNotice] = useState(true);
  const [pending, setPending] = useState(false);
  const [focusRequest, setFocusRequest] = useState<{ target: FocusTarget } | null>(null);
  const busy = useRef(false);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const noticeRef = useRef<HTMLParagraphElement>(null);
  const active = useRef<AbortController | null>(null);
  const successNotice = !registration && query.get("conta") === "criada" && showInitialNotice;
  const expiredNotice = !registration && query.get("sessao") === "expirada" && showInitialNotice;

  useEffect(() => {
    headingRef.current?.focus();
    return () => active.current?.abort();
  }, []);

  useEffect(() => {
    if (pending || !focusRequest) return;
    if (focusRequest.target === "notice") noticeRef.current?.focus();
    else document.getElementById(focusRequest.target)?.focus();
  }, [focusRequest, pending]);

  function update(field: Field, value: string) {
    setValues((previous) => ({ ...previous, [field]: value }));
    setErrors((previous) => ({ ...previous, [field]: undefined }));
    setNotice(null);
  }

  function focusErrors(nextErrors: FieldErrors) {
    setFocusRequest({
      target: fieldOrder.find((field) => nextErrors[field]) || "notice",
    });
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy.current) return;
    setShowInitialNotice(false);
    setNotice(null);
    const nextErrors = validate(values, mode);
    setErrors(nextErrors);
    if (Object.values(nextErrors).some(Boolean)) {
      setNotice("Confira os campos indicados.");
      focusErrors(nextErrors);
      return;
    }
    busy.current = true;
    setPending(true);
    const controller = new AbortController();
    active.current = controller;
    let navigating = false;
    try {
      const credentials = { email: values.email.trim().toLowerCase(), password: values.password };
      if (registration) {
        await authApi.register({ ...credentials, name: values.name.trim() }, controller.signal);
        if (controller.signal.aborted) return;
        router.replace("/entrar?conta=criada");
      } else {
        await authApi.login(credentials, controller.signal);
        if (controller.signal.aborted) return;
        router.replace("/empresas");
      }
      navigating = true;
    } catch (error) {
      if (controller.signal.aborted) return;
      if (error instanceof AuthApiError) {
        if (error.status === 422) {
          const fieldErrors: FieldErrors = {};
          const supportedFields: Field[] = registration
            ? ["name", "email", "password"]
            : ["email", "password"];
          for (const field of supportedFields) {
            if (error.fields?.[field]) fieldErrors[field] = error.fields[field];
          }
          setErrors(fieldErrors);
          setNotice(error.message);
          focusErrors(fieldErrors);
        } else if (error.status === 409 && registration) {
          setErrors({ email: error.message });
          setNotice(error.message);
          setFocusRequest({ target: "email" });
        } else {
          setNotice(error.message);
          setFocusRequest({ target: "notice" });
        }
      } else {
        setNotice("Não foi possível concluir a solicitação. Tente novamente.");
        setFocusRequest({ target: "notice" });
      }
    } finally {
      if (!controller.signal.aborted) {
        setValues((previous) => ({ ...previous, password: "", confirmation: "" }));
        // Keep the one-flight guard set until the new route replaces this form.
        if (!navigating) {
          busy.current = false;
          setPending(false);
        }
      }
    }
  }

  const title = registration ? "Criar conta" : "Entrar";
  const description = registration
    ? "A conta é sua, não da empresa. Depois de criada, um administrador vincula você às empresas em que vai trabalhar."
    : "Use o e-mail e a senha da sua conta.";

  return (
    <AuthShell title={title} description={description} headingRef={headingRef}>
      {successNotice && <p className="notice notice-success form-notice" role="status">Conta criada. Entre para continuar.</p>}
      {expiredNotice && !successNotice && <p className="notice notice-neutral form-notice" role="status">Sua sessão não está ativa. Entre para continuar.</p>}
      <span className="sr-only" role="status" aria-live="polite">{pending ? (registration ? "Criando conta…" : "Entrando…") : ""}</span>
      <form className="auth-form" onSubmit={submit} noValidate aria-busy={pending}>
        {notice && (
          <p ref={noticeRef} tabIndex={-1} className="notice notice-error" role="alert">{notice}</p>
        )}
        {registration && (
          <FieldControl field="name" label="Nome completo" placeholder="Como você aparece para o time" value={values.name} onChange={(value) => update("name", value)} error={errors.name} autoComplete="name" disabled={pending} />
        )}
        <FieldControl field="email" label="E-mail" placeholder="voce@empresa.com.br" value={values.email} onChange={(value) => update("email", value)} error={errors.email} autoComplete={registration ? "email" : "username"} type="email" disabled={pending} />
        <FieldControl field="password" label="Senha" placeholder={registration ? "Mínimo de 8 caracteres" : "Digite sua senha"} value={values.password} onChange={(value) => update("password", value)} error={errors.password} autoComplete={registration ? "new-password" : "current-password"} type="password" disabled={pending} hint={registration ? "Use pelo menos 8 caracteres." : undefined} />
        {registration && (
          <FieldControl field="confirmation" label="Confirmar senha" placeholder="Repita a senha" value={values.confirmation} onChange={(value) => update("confirmation", value)} error={errors.confirmation} autoComplete="new-password" type="password" disabled={pending} />
        )}
        <button className="button button-primary" type="submit" disabled={pending}>
          {pending && <span className="spinner" aria-hidden="true" />}
          <span>{pending ? (registration ? "Criando conta…" : "Entrando…") : title}</span>
        </button>
      </form>
      <p className="auth-navigation">
        <span>{registration ? "Já tem conta?" : "Não tem conta?"}</span>
        {pending ? <span aria-disabled="true">{registration ? "Entrar" : "Criar conta"}</span> : <Link href={registration ? "/entrar" : "/criar-conta"}>{registration ? "Entrar" : "Criar conta"}</Link>}
      </p>
      {!registration && (
        <p className="auth-hint">
          <svg width="17" height="17" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>
          <span>Sessão de 8 h, sem renovação automática. Ao expirar, é preciso entrar de novo.</span>
        </p>
      )}
    </AuthShell>
  );
}
