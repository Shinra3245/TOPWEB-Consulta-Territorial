import React from "react";
import { useDelayedFlag } from "../hooks/useDelayedFlag";
import "./geo-pulse.css";

// Derivado de ATLAS frontend/src/components/GeoPulse.jsx @9047da8: se retira
// la marca ATLAS y los pasos de análisis; se conserva el contorno animado.
const CONTOUR = "M120 57C140 52 141 68 159 69C180 71 169 88 184 100C199 115 183 130 183 145C181 162 159 155 149 168C135 183 119 169 102 174C83 178 81 158 64 155C44 152 56 132 46 118C36 100 56 91 62 76C69 60 88 68 99 59C106 53 113 59 120 57Z";

export function GeoPulseIcon({ compact = false }) {
  const size = compact ? 88 : 64;
  return (
    <span className={`geo-pulse-icon${compact ? " geo-pulse-icon-compact" : ""}`} aria-hidden="true">
      <svg viewBox="0 0 240 240" fill="none">
        {[0, 1, 2].map((index) => (
          <path key={index} className="geo-pulse-wave" style={{ "--wave-index": index }} d={CONTOUR} stroke={index === 0 ? "#0E7490" : "#0891B2"} strokeWidth="1.5" />
        ))}
        <image href="/mark.svg" x={(240 - size) / 2} y={(240 - size) / 2} width={size} height={size} preserveAspectRatio="xMidYMid meet" />
      </svg>
    </span>
  );
}

export function GeoPulse({ title = "Consultando…", detail, variant = "panel", delay = 0 }) {
  const visible = useDelayedFlag(true, delay);
  if (!visible) return null;
  return (
    <div className={`geo-pulse geo-pulse-${variant}`} role="status" aria-live="polite">
      <GeoPulseIcon />
      <div className="geo-pulse-copy">
        <strong className="geo-pulse-title">{title}</strong>
        {detail && <p className="geo-pulse-detail">{detail}</p>}
      </div>
    </div>
  );
}
