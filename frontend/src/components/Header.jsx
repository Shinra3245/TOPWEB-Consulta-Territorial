import React from "react";
import { Logo } from "./UI";

export const RUTAS = [
  { id: "inicio", etiqueta: "Estado", hash: "#/" },
  { id: "catalogo", etiqueta: "Catálogo", hash: "#/catalogo" },
  { id: "mapa", etiqueta: "Mapa", hash: "#/mapa" },
  { id: "acceso", etiqueta: "Acceso", hash: "#/acceso" },
];

// Estructura derivada del encabezado de sistema de ATLAS
// (frontend/src/components/Header.jsx @9047da8), sin sesión, planes ni guía.
export function Header({ ruta }) {
  return (
    <header className="site-header system-header">
      <div className="container header-inner">
        <Logo />
        <nav className="navigation" aria-label="Principal">
          {RUTAS.map((r) => (
            <a key={r.id} href={r.hash} aria-current={ruta === r.id ? "page" : undefined} className={ruta === r.id ? "is-active" : ""}>
              {r.etiqueta}
            </a>
          ))}
        </nav>
      </div>
    </header>
  );
}
