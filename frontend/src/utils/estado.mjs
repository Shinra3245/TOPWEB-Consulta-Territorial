import { APIError, esNoConfigurada } from "../services/api.mjs";
import { normalizarLista } from "./localidades.mjs";

// Traduce el resultado de una llamada (Promise.allSettled) a un estado de UI.
// Estados: ok | not_configured | dependency_unavailable | auth_required | forbidden | error | empty
export function estadoDeRecurso(resultado, { lista = null } = {}) {
  if (resultado.status === "fulfilled") {
    if (lista) {
      const items = lista(resultado.value);
      return items.length
        ? { estado: "ok", items }
        : { estado: "empty", items: [] };
    }
    return { estado: "ok", data: resultado.value };
  }
  const e = resultado.reason;
  if (e instanceof APIError && e.code === "DEPENDENCY_UNAVAILABLE")
    return { estado: "dependency_unavailable", mensaje: e.message };
  if (esNoConfigurada(e)) return { estado: "not_configured", mensaje: e.message };
  if (e instanceof APIError && e.status === 401)
    return { estado: "auth_required", mensaje: e.message };
  if (e instanceof APIError && e.status === 403)
    return { estado: "forbidden", mensaje: e.message };
  return { estado: "error", mensaje: e?.message || "Error desconocido." };
}

export const extraerLocalidades = (cuerpo) =>
  normalizarLista(Array.isArray(cuerpo) ? cuerpo : cuerpo?.localidades);

export const extraerFuentes = (cuerpo) =>
  Array.isArray(cuerpo) ? cuerpo : Array.isArray(cuerpo?.fuentes) ? cuerpo.fuentes : [];

// Texto veraz para un 200 de /ready: la base se comprobó (conexión y migración), la
// identidad SOLO en configuración (Firebase no se contacta). Acepta el alias obsoleto
// `identity`. Devuelve null si el cuerpo no cumple (no se afirma nada).
export function describirReady(data) {
  const c = data?.status === "ready" ? data.checks : null;
  if (!c || c.database !== "ok") return null;
  const configurada = (c.identity_configured ?? c.identity) === "ok";
  if (!configurada || c.identity_verified === true) return null;
  return "Base de datos verificada (conexión y migración). Identidad: solo se comprobó que el proyecto Firebase esté configurado; Firebase no fue contactado ni verificado.";
}
