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
// Ciclo de sesión con el módulo REAL de Andrés (sesionFirebase.mjs) y un SDK Firebase SIMULADO que emite el token
// de prueba: inicio de sesión -> Bearer -> 200; cierre de sesión -> sin token, sin tocar la red.
const { crearSesionFirebase } = await imp("services/sesionFirebase.mjs");
let usuarioActual = null;
const oyentes = new Set();
const emitir = () => oyentes.forEach((f) => f(usuarioActual));
const sdk = {
  getApps: () => [], getApp: () => ({}), initializeApp: () => ({}), getAuth: () => ({}),
  browserSessionPersistence: "session", setPersistence: async () => {},
  onAuthStateChanged: (_a, f) => { oyentes.add(f); f(usuarioActual); return () => oyentes.delete(f); },
  signInWithEmailAndPassword: async (_a, correo) => { usuarioActual = { email: correo, getIdToken: async () => tokenOk }; emitir(); return { user: usuarioActual }; },
  signOut: async () => { usuarioActual = null; emitir(); },
};
const sesion = crearSesionFirebase({ config: { apiKey: "k", authDomain: "d", projectId: "p", appId: "a" }, sdk });
await sesion.lista;
let visto = null;
sesion.suscribir((u) => { visto = u; });
let llamadasRed = 0;
const contado = (u, o) => { llamadasRed++; return fetchImpl(u, o); };
const clienteSesion = crearCliente(async () => (visto ? visto.getIdToken() : null), contado);
const antes = await rec(clienteSesion("/fuentes"));
await sesion.iniciarSesion("prueba@example.com", "no-se-usa");
const durante = await rec(clienteSesion("/fuentes"));
const redAntesDeSalir = llamadasRed;
await sesion.cerrarSesion();
const despues = await rec(clienteSesion("/fuentes"));
out.ciclo_sesion = {
  antes_de_entrar: { estado: est.estadoDeRecurso(antes).estado, codigo: antes.reason?.code },
  sesion_iniciada: est.estadoDeRecurso(durante, { lista: est.extraerFuentes }).estado,
  tras_cerrar: { estado: est.estadoDeRecurso(despues).estado, codigo: despues.reason?.code },
  sin_red_sin_token: redAntesDeSalir === 1 && llamadasRed === 1,
};
const nc = crearSesionFirebase({ config: {}, sdk });
out.sin_configuracion = { configurada: nc.configurada, rechaza: await nc.iniciarSesion("a@b.c", "x").then(() => false, (e) => e.message) };
console.log(JSON.stringify(out));
