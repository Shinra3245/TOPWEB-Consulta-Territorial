import React from "react";
import { LockKeyhole } from "lucide-react";
import { Notice } from "../components/UI";

// Pantalla de acceso PENDIENTE: no pide credenciales ni valida nada.
// Inspirada en la pantalla Access de ATLAS (frontend/src/pages/Access.jsx
// @9047da8); formulario, registro y planes retirados.
export function Acceso() {
  return (
    <main className="container page access-pending" id="contenido">
      <span className="access-icon" aria-hidden="true"><LockKeyhole size={28} /></span>
      <p className="eyebrow"><span />Acceso</p>
      <h1>Acceso pendiente de implementación</h1>
      <p className="lead">
        La autenticación con Firebase y los roles (consulta y administración) se incorporarán
        en una siguiente etapa. Por ahora esta pantalla no solicita correo ni contraseña.
      </p>
      <Notice tone="warning">No hay sesión, registro ni administración disponibles en esta versión.</Notice>
    </main>
  );
}
