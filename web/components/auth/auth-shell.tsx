import type { ReactNode, Ref } from "react";

function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`brand${compact ? " brand--compact" : ""}`} aria-label="Trama, plataforma de dados">
      <span className="brand-mark" aria-hidden="true">
        <svg width="28" height="28" viewBox="0 0 32 32" fill="none">
          <path d="M5 10h15a5 5 0 0 1 0 10H5M12 5v22M20 5v22M5 15h22M5 25h15a5 5 0 0 0 5-5V5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
      <span className="brand-copy">
        <span className="brand-name">trama<span className="brand-dot">.</span></span>
        <span className="brand-caption">PLATAFORMA DE DADOS</span>
      </span>
    </div>
  );
}

function EditorialPanel() {
  return (
    <aside className="editorial-panel" aria-hidden="true">
      <Brand />
      <div className="editorial-content">
        <span className="editorial-kicker"><span className="editorial-dot" /> IDENTIDADE E ACESSO</span>
        <p className="editorial-heading">Dados em<br />uma só trama<span>.</span></p>
        <p className="editorial-description">Ingestão, centralização e análise de dados, com acesso por empresa.</p>
      </div>
      <svg className="editorial-weave" width="520" height="420" viewBox="0 0 520 420" fill="none" aria-hidden="true">
        <g stroke="currentColor" strokeWidth="1.2">
          {Array.from({ length: 10 }, (_, i) => (
            <path key={`a${i}`} d={`M${-190+i*36} 420V${195-i*18}Q${-190+i*36} ${110-i*18} ${-105+i*36} ${110-i*18}H530`} />
          ))}
          {Array.from({ length: 10 }, (_, i) => (
            <path key={`b${i}`} d={`M${240+i*36} 425V${200+i*15}Q${240+i*36} ${120+i*15} ${160+i*36} ${120+i*15}H-30`} />
          ))}
        </g>
      </svg>
      <div className="editorial-footer"><span>TRAMA</span><span>01 / ACESSO</span></div>
    </aside>
  );
}

export function AuthShell({ title, description, headingRef, children }: {
  title: string;
  description: string;
  headingRef?: Ref<HTMLHeadingElement>;
  children: ReactNode;
}) {
  return (
    <div className="auth-layout">
      <EditorialPanel />
      <main className="auth-main">
        <div className="auth-frame">
          <Brand compact />
          <section className="auth-card" aria-labelledby="auth-heading">
            <header className="auth-header">
              <h1 id="auth-heading" tabIndex={-1} ref={headingRef}>{title}</h1>
              <p>{description}</p>
            </header>
            {children}
          </section>
          <p className="auth-meta">Trama <span aria-hidden="true">·</span> Identidade e acesso</p>
        </div>
      </main>
    </div>
  );
}

export function AuthLoading({ title }: { title: string }) {
  return (
    <AuthShell title={title} description="Aguarde um momento.">
      <div className="loading-state" role="status"><span className="spinner" aria-hidden="true" /> Carregando…</div>
    </AuthShell>
  );
}
