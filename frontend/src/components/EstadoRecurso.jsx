import React from "react";
import { Badge } from "./Badge";

const ETIQUETAS = {
  ok: ["available", "Disponible"],
  not_configured: ["pending", "No configurado"],
  auth_required: ["partial", "Requiere acceso"],
  forbidden: ["missing", "Sin permiso"],
  empty: ["partial", "Sin registros"],
  error: ["missing", "Sin conexión o con error"],
};

export function EstadoRecurso({ estado }) {
  const [tono, texto] = ETIQUETAS[estado] || ["partial", "Desconocido"];
  return <Badge tono={tono}>{texto}</Badge>;
}
