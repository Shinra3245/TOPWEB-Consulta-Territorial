import React from "react";
import { AlertCircle, Info } from "lucide-react";
import { GeoPulseIcon } from "./GeoPulse";

// Primitivas derivadas de ATLAS frontend/src/components/UI.jsx @9047da8
// (Button, Notice, ErrorNotice); Logo y resto retirados.
export function Logo({ light = false }) {
  return (
    <a className={`brand${light ? " brand-light" : ""}`} href="#/" aria-label="Consulta Territorial, inicio">
      <img className="brand-mark" src="/mark.svg" alt="" width="40" height="40" />
      <span className="brand-text">
        <strong>CONSULTA</strong>
        <strong>TERRITORIAL</strong>
        <small>Celaya · ITER 2020</small>
      </span>
    </a>
  );
}

export function Button({ children, icon: Icon, variant = "primary", className = "", loading = false, disabled = false, ...props }) {
  return (
    <button className={`button button-${variant} ${className}`} disabled={disabled || loading} aria-busy={loading || undefined} {...props}>
      {loading ? <GeoPulseIcon compact /> : Icon && <Icon size={18} aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Notice({ children, tone = "info", className = "", role }) {
  return (
    <div className={`notice notice-${tone} ${className}`} role={role}>
      <Info size={18} aria-hidden="true" />
      <span>{children}</span>
    </div>
  );
}

export function ErrorNotice({ titulo = "No pudimos completar la consulta", error, reintentar }) {
  return (
    <div className="error-box" role="alert">
      <AlertCircle size={24} aria-hidden="true" />
      <div>
        <strong>{titulo}</strong>
        <p>{error}</p>
        {reintentar && <Button variant="outline" onClick={reintentar}>Reintentar</Button>}
      </div>
    </div>
  );
}
