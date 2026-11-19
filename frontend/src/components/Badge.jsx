import React from "react";

// Derivado de Badge en ATLAS frontend/src/components/UI.jsx @9047da8; el
// tono se pasa directo (sin catálogo de estados de ATLAS).
export function Badge({ tono = "partial", children }) {
  return (
    <span className={`badge badge-${tono}`}>
      <span className="status-dot" aria-hidden="true" />
      {children}
    </span>
  );
}
