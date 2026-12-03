// T11: ejecuta los módulos REALES de la interfaz administrativa contra la API. Tokens SIMULADOS; sin Firebase real.
// Uso: node admin_t11.mjs <frontendDir> <baseUrl> <tokenAdmin> <tokenConsulta> <tokenSinRegistro>
import { pathToFileURL } from "node:url";
import { join } from "node:path";

const [, , frontendDir, base, tokAdmin, tokConsulta, tokSin] = process.argv;
const imp = (rel) => import(pathToFileURL(join(frontendDir, "src", rel)).href);
const { crearCliente, ApiError } = await imp("services/clienteAutenticado.mjs");
const { importarCsv } = await imp("services/archivos.mjs");
const a = await imp("utils/admin.mjs");
const { rutaDetalle } = await imp("utils/ficha.mjs");
const { crearGestorOperacion } = await imp("hooks/gestorOperacion.mjs");

const fetchImpl = (u, o) => fetch(base + u, o);
let llamadas = 0;
const contar = (u, o) => { llamadas++; return fetchImpl(u, o); };
const gestor = (token) => crearGestorOperacion({ crearCliente: (t) => crearCliente(t, contar) });
const espera = () => new Promise((r) => setTimeout(r, 100));
const out = {};

async function correr(token, clave, operacion) {
  const g = gestor();
  g.cambiarSesion(clave);
  await g.ejecutar({ clave, obtenerToken: async () => token, operacion });
  const e = g.obtener();
  g.detener();
  return e;
}
const resumen = (e) => (e.fase === "ok" ? { fase: "ok" } : { fase: e.fase, tipo: e.error?.tipo, status: e.error?.status, campos: e.error?.campos && Object.keys(e.error.campos).length ? Object.keys(e.error.campos).sort() : undefined, filas: e.error?.filas?.length ? e.error.filas.map((f) => [f.fila, f.columna, f.codigo]) : undefined });

const locs = (await crearCliente(async () => tokAdmin, fetchImpl)("/localidades")).localidades;
const CV = locs[0].clave_oficial;
const ind = a.FORMULARIO_VACIO;
const adm = crearCliente(async () => tokAdmin, fetchImpl);
// Lo que hay de IND_T11 en un periodo según la API (lectura real, no lo que diga la interfaz).
const hay = async (per) => { try { return (await adm(rutaDetalle(CV, per))).observaciones.filter((o) => o.indicador === "IND_T11").map((o) => o.valor); } catch { return []; } };

const formAlta = { ...ind, localidad: CV, indicador: "IND_T11", periodo: "2020", valor: "0", estado: "DISPONIBLE", fuente: "INEGI_CENSO_2020" };

// El administrador prepara un indicador propio con la API admin (el UI solo cubre observaciones).
await adm("/admin/indicadores", { method: "POST", body: { clave: "IND_T11", descripcion: "T11", unidad: "persona", universo: "U" } });

// --- alta con el cero como valor; lectura que rellena el formulario; cambio; baja
const alta = a.construirAlta(formAlta);
const rAlta = await correr(tokAdmin, "autenticada:u-a", (c, s) => c(a.RUTA_OBSERVACIONES, { method: "POST", body: alta.cuerpo, signal: s }));
out.alta = { ...resumen(rAlta), valor: rAlta.resultado && a.validarObservacionAdmin(rAlta.resultado).valor };
const detalle = await adm(rutaDetalle(CV, 2020));
out.formulario_leido = a.formularioDesdeDetalle(detalle, CV, "IND_T11", 2020);
const cambio = a.construirCambio({ ...formAlta, estado: "RESERVADO", valor: "", nota: "Reservado" });
const rCambio = await correr(tokAdmin, "autenticada:u-a", (c, s) => c(a.rutaObservacion(CV, "IND_T11", 2020), { method: "PATCH", body: cambio.cuerpo, signal: s }));
out.cambio = { ...resumen(rCambio), valor: rCambio.resultado?.valor ?? null, estado: rCambio.resultado?.estado };
const rDup = await correr(tokAdmin, "autenticada:u-a", (c, s) => c(a.RUTA_OBSERVACIONES, { method: "POST", body: alta.cuerpo, signal: s }));
out.duplicado = resumen(rDup);
out.mensaje_409 = rDup.error?.mensaje;

// --- 422 por campo (valor decimal, periodo fuera de rango) sin escribir
const malo = a.construirAlta({ ...formAlta, valor: "1.5", periodo: "1800" });
out.validacion = resumen(await correr(tokAdmin, "autenticada:u-a", (c, s) => c(a.RUTA_OBSERVACIONES, { method: "POST", body: malo.cuerpo, signal: s })));
const antes = llamadas;

// --- 401 sin token: no hay red; 403 consulta y sin registro
const sinToken = crearGestorOperacion({ crearCliente: (t) => crearCliente(t, (...x) => { throw new Error("no debe haber red"); }) });
sinToken.cambiarSesion("sin_sesion:");
await sinToken.ejecutar({ clave: "sin_sesion:", obtenerToken: async () => null, operacion: (c, s) => c(a.RUTA_OBSERVACIONES, { method: "POST", body: alta.cuerpo, signal: s }) });
out.sin_token = resumen(sinToken.obtener());
out.consulta_403 = resumen(await correr(tokConsulta, "autenticada:u-c", (c, s) => c(a.RUTA_OBSERVACIONES, { method: "POST", body: alta.cuerpo, signal: s })));
out.sin_registro_403 = resumen(await correr(tokSin, "autenticada:x", (c, s) => c(a.rutaObservacion(CV, "IND_T11", 2020), { method: "DELETE", signal: s })));
out.mensaje_403 = a.errorDeAdmin(new ApiError(403, { error: "FORBIDDEN", message: "x" })).mensaje;

// --- baja
const rBaja = await correr(tokAdmin, "autenticada:u-a", (c, s) => c(a.rutaObservacion(CV, "IND_T11", 2020), { method: "DELETE", signal: s }));
out.baja = resumen(rBaja);
out.baja_inexistente = resumen(await correr(tokAdmin, "autenticada:u-a", (c, s) => c(a.rutaObservacion(CV, "IND_T11", 2020), { method: "DELETE", signal: s })));

// --- importación CSV: éxito; error con rollback total; el archivo viaja por el servicio real importarCsv
const H = "clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente\n";
const fila = (v, est = "DISPONIBLE", ind = "IND_T11", per = 2021) => `${CV},${locs[0].nombre},${ind},${per},persona,${v},${est},INEGI_CENSO_2020\n`;
const imp1 = async (texto, token = tokAdmin) => correr(token, "autenticada:u-a", (c, s) => importarCsv(c, a.RUTA_IMPORTACION, a.CAMPO_ARCHIVO, new Blob([texto], { type: "text/csv" }), s));
const rOk = await imp1(H + fila(0) + fila(7, "DISPONIBLE", "IND_T11", 2022));
out.csv_ok = { ...resumen(rOk), insertadas: rOk.resultado && a.validarResultadoImportacion(rOk.resultado).insertadas, en_bd: [await hay(2021), await hay(2022)] };
const rMalo = await imp1(H + fila(1, "DISPONIBLE", "IND_T11", 2023) + fila("x") + fila("", "DISPONIBLE", "IND_T11", 2024));
out.csv_errores = { ...resumen(rMalo), rollback: rMalo.error?.rollback, sin_cambios: (await hay(2023)).length === 0 && (await hay(2024)).length === 0 };
out.csv_consulta_403 = resumen(await imp1(H + fila(3, "DISPONIBLE", "IND_T11", 2030), tokConsulta));
out.csv_sin_nota = resumen(await imp1(H + fila("", "RESERVADO", "IND_T11", 2031)));
out.csv_no_csv = resumen(await correr(tokAdmin, "autenticada:u-a", (c, s) => importarCsv(c, a.RUTA_IMPORTACION, a.CAMPO_ARCHIVO, new Blob(["{}"], { type: "application/json" }), s)));

// --- cierre de sesión con una operación en vuelo: nada reaparece
const g = gestor();
g.cambiarSesion("autenticada:u-a");
const p = g.ejecutar({ clave: "autenticada:u-a", obtenerToken: async () => tokAdmin, operacion: (c, s) => c(a.RUTA_OBSERVACIONES, { method: "POST", body: { ...alta.cuerpo, periodo: 2040 }, signal: s }) });
g.cambiarSesion("sin_sesion:");
await p; await espera();
out.logout_en_vuelo = g.obtener();
out.logout_tras_error = await (async () => {
  const g2 = gestor();
  g2.cambiarSesion("autenticada:u-c");
  await g2.ejecutar({ clave: "autenticada:u-c", obtenerToken: async () => tokConsulta, operacion: (c, s) => c(a.RUTA_OBSERVACIONES, { method: "POST", body: alta.cuerpo, signal: s }) });
  const antesFase = g2.obtener().fase;
  g2.cambiarSesion("sin_sesion:");
  return { antes: antesFase, despues: g2.obtener() };
})();
console.log(JSON.stringify(out));
