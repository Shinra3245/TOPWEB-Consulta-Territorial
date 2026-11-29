import { APIError, esNoConfigurada } from "../services/api.mjs";
import { normalizarLista } from "./localidades.mjs";

// Traduce el resultado de una llamada (Promise.allSettled) a un estado de UI.
// Estados: ok | not_configured | auth_required | forbidden | error | empty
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
