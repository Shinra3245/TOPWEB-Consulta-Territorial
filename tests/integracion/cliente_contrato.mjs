// Ejecuta el cliente REAL del frontend (FRONTEND_DIR/src) contra un backend de prueba y
// imprime un JSON con lo que la interfaz concluiría. Tokens SIMULADOS; no usa Firebase.
// Uso: node cliente_contrato.mjs <frontendDir> <baseUrl> <tokenConsulta> <tokenSinRegistro>
import { pathToFileURL } from "node:url";
import { join } from "node:path";

const [, , frontendDir, base, tokenOk, tokenSin] = process.argv;
const imp = (rel) => import(pathToFileURL(join(frontendDir, "src", rel)).href);
const { api } = await imp("services/api.mjs");
const { crearCliente } = await imp("services/clienteAutenticado.mjs");
const est = await imp("utils/estado.mjs");

const fetchImpl = (u, o) => fetch(base + u, o);
const rec = (p, opts) => p.then((value) => ({ status: "fulfilled", value }), (reason) => ({ status: "rejected", reason }));
const resumen = (r, extra) => {
  const e = est.estadoDeRecurso(r, extra);
  return { estado: e.estado, items: e.items?.length, codigo: r.reason?.code, http: r.reason?.status };
};
const out = {};
const publico = { fetchImpl };

out.health = resumen(await rec(api.health(publico)));
out.ready = resumen(await rec(api.ready(publico)));
// Cliente público (sin sesión): las rutas protegidas deben dar 401 -> «requiere acceso»
out.sin_token_localidades = resumen(await rec(api.localidades(publico)), { lista: est.extraerLocalidades });
out.sin_token_fuentes = resumen(await rec(api.fuentes(publico)), { lista: est.extraerFuentes });
// Con token de un usuario registrado
const ok = crearCliente(async () => tokenOk, fetchImpl);
const locs = await rec(ok("/localidades"));
const fts = await rec(ok("/fuentes"));
out.con_token_localidades = resumen(locs, { lista: est.extraerLocalidades });
out.con_token_fuentes = resumen(fts, { lista: est.extraerFuentes });
const lista = est.estadoDeRecurso(locs, { lista: est.extraerLocalidades }).items ?? [];
out.localidades_formato = lista.length ? {
  claves_texto_9: lista.every((l) => typeof l.clave_oficial === "string" && /^[0-9]{9}$/.test(l.clave_oficial)),
  ids_positivos: lista.every((l) => Number.isInteger(l.id) && l.id > 0),
  coordenadas_par: lista.every((l) => (l.latitud === null) === (l.longitud === null)),
} : null;
out.fuentes_codigos = (est.estadoDeRecurso(fts, { lista: est.extraerFuentes }).items ?? []).map((f) => f.codigo);
const a = lista[0]?.clave_oficial, b = lista[1]?.clave_oficial;
if (a) {
  const d = await rec(ok(`/localidades/${a}?periodo=2020`));
  out.detalle = resumen(d);
  out.detalle_campos = d.value ? { observaciones: d.value.observaciones.map((o) => [o.indicador, o.valor, o.estado, o.fuente, typeof o.universo]), fuentes: d.value.fuentes.map((f) => f.codigo) } : null;
  const c = await rec(ok(`/comparaciones?localidad_a=${a}&localidad_b=${b}&periodo=2020`));
  out.comparacion = resumen(c);
  out.comparacion_campos = c.value ? Object.keys(c.value).sort() : null;
  out.comparacion_misma = resumen(await rec(ok(`/comparaciones?localidad_a=${a}&localidad_b=${a}&periodo=2020`)));
  out.detalle_periodo_inexistente = resumen(await rec(ok(`/localidades/${a}?periodo=1999`)));
}
// Usuario autenticado en Firebase (simulado) pero sin registro en PostgreSQL -> 403
out.sin_registro = resumen(await rec(crearCliente(async () => tokenSin, fetchImpl)("/localidades")));
// Token inválido -> 401
out.token_invalido = resumen(await rec(crearCliente(async () => "no.es.jwt", fetchImpl)("/localidades")));
console.log(JSON.stringify(out));
