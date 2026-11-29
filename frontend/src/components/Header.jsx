import React from "react";
import { Logo } from "./UI";
import { urlDeComparacion, urlDeSeleccion } from "../utils/seleccion.mjs";

export const RUTAS = [
  { id: "catalogo", etiqueta: "Catálogo", hash: "#/catalogo" },
  { id: "mapa", etiqueta: "Mapa", hash: "#/mapa" },
  { id: "comparar", etiqueta: "Comparar", hash: "#/comparar" },
  { id: "prototipos", etiqueta: "Prototipos", hash: "#/prototipos" },
  { id: "acceso", etiqueta: "Acceso", hash: "#/acceso" },
];

// Estructura derivada del encabezado de sistema de ATLAS
// (frontend/src/components/Header.jsx @9047da8), sin sesión, planes ni guía.
export function Header({ ruta, seleccionada, comparacion }) {
  return (
    <header className="site-header system-header">
      <div className="container header-inner">
        <div className="masthead">
          <Logo />
          <span className="masthead-rule" aria-hidden="true" />
          <span className="masthead-edition">Cuaderno territorial<br /><strong>Celaya · ITER 2020</strong></span>
        </div>
        <nav className="navigation" aria-label="Principal">
          {RUTAS.map((r) => (
            <a
              key={r.id}
              href={
                r.id === "comparar" && comparacion
                  ? urlDeComparacion(comparacion.a, comparacion.b)
                  : seleccionada && ["catalogo", "mapa"].includes(r.id)
                  ? urlDeSeleccion(r.id, seleccionada)
                  : r.hash
              }
              aria-current={ruta === r.id ? "page" : undefined}
              className={ruta === r.id ? "is-active" : ""}
            >
              {r.etiqueta}
            </a>
          ))}
        </nav>
      </div>
    </header>
  );
}
