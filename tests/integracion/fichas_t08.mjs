// Ejecuta los módulos REALES del frontend (detalle, comparación, descarga de PDF) contra un backend de prueba.
// Tokens SIMULADOS; no usa Firebase. Uso: node fichas_t08.mjs <frontendDir> <baseUrl> <tokenConsulta> <tokenSinRegistro> <dirSalida>
import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { writeFileSync } from "node:fs";

const [, , frontendDir, base, tokenOk, tokenSin, salida] = process.argv;
const imp = (rel) => import(pathToFileURL(join(frontendDir, "src", rel)).href);
const { crearCliente } = await imp("services/clienteAutenticado.mjs");
const { descargarFicha } = await imp("services/archivos.mjs");
const f = await imp("utils/ficha.mjs");
const { crearGestorFicha } = await imp("hooks/gestorFicha.mjs");
const { observacionesParaTabla } = await imp("utils/seleccion.mjs");

const fetchImpl = (u, o) => fetch(base + u, o);
const ok = crearCliente(async () => tokenOk, fetchImpl);
const sinRegistro = crearCliente(async () => tokenSin, fetchImpl);
const sinToken = crearCliente(async () => null, (...a) => { throw new Error("no debe haber red sin token"); });
const rec = (p) => p.then((value) => ({ value }), (error) => ({ error }));
const err = (r) => (r.error ? { http: r.error.status, codigo: r.error.code } : null);
const out = {};

const locs = (await ok("/localidades")).localidades;
const [A, B] = [locs[0].clave_oficial, locs[1].clave_oficial];
out.claves = [A, B];

// --- detalle y comparación validados con las funciones reales de la interfaz
const detalle = f.validarDetalle(await ok(f.rutaDetalle(A)), A);
out.detalle = {
  periodo: detalle.periodo,
  indicadores: detalle.observaciones.map((o) => o.indicador),
  filas: observacionesParaTabla(detalle.observaciones).map((o) => [o.indicador, o.conteo, o.estado, o.fuente, o.unidad, typeof o.universo]),
  fuentes: detalle.fuentes.map((x) => [x.codigo, x.fecha_consulta]),
};
const comp = f.validarComparacion(await ok(f.rutaComparacion(A, B)), A, B);
out.comparacion = {
  indicadores: comp.indicadores.map((i) => [i.indicador.clave, i.a?.valor ?? null, i.b?.valor ?? null, i.indicador.unidad]),
  nombres: [comp.localidadA.nombre, comp.localidadB.nombre],
};

// --- gestor real de fichas con un ciclo de sesión simulado
const g = crearGestorFicha({ crearCliente: (t) => crearCliente(t, fetchImpl) });
const espera = () => new Promise((r) => setTimeout(r, 150));
g.configurar({ clave: "autenticada:u", autenticada: true, obtenerToken: async () => tokenOk }, { ruta: f.rutaDetalle(A), validar: (c) => f.validarDetalle(c, A) });
await espera();
const conSesion = g.obtener().fase;
g.configurar({ clave: "sin_sesion:", autenticada: false, obtenerToken: async () => null }, { ruta: f.rutaDetalle(A), validar: (c) => f.validarDetalle(c, A) });
out.gestor = { con_sesion: conSesion, tras_salir: g.obtener().fase, datos_tras_salir: g.obtener().datos };
g.detener();

// --- errores reales como los clasifica la interfaz
const estado = async (p) => { const r = await rec(p); return r.error ? f.estadoDeFicha(r.error).estado : "ok"; };
out.errores = {
  sin_token: err(await rec(sinToken(f.rutaDetalle(A)))),
  sin_registro: await estado(sinRegistro(f.rutaDetalle(A))),
  localidad_inexistente: await estado(ok(f.rutaDetalle("999999999"))),
  periodo_sin_datos: await estado(ok(f.rutaDetalle(A, 1999))),
  comparacion_igual: await estado(ok(f.rutaComparacion(A, A))),
};

// --- descarga REAL (servicios archivos.mjs + clienteAutenticado.mjs) con document/URL simulados
async function descargar(cliente, ruta, params, nombre) {
  const original = { document: globalThis.document, crear: URL.createObjectURL, revocar: URL.revokeObjectURL };
  const guardados = [];
  URL.createObjectURL = (blob) => { guardados.push(blob); return "blob:t"; };
  URL.revokeObjectURL = () => {};
  const enlaces = [];
  globalThis.document = { createElement: () => { const l = { click() { enlaces.push({ download: l.download }); } }; return l; } };
  try {
    await descargarFicha(cliente, ruta, params, nombre);
    return { blob: guardados[0], enlaces };
  } finally {
    globalThis.document = original.document; URL.createObjectURL = original.crear;
    URL.revokeObjectURL = original.revocar;
  }
}
const individual = await descargar(ok, f.rutaPdfDetalle(A), { periodo: f.PERIODO }, f.nombrePdfDetalle(A));
const comparativo = await descargar(ok, f.rutaPdfComparacion(), { localidad_a: A, localidad_b: B, periodo: f.PERIODO }, f.nombrePdfComparacion(A, B));
writeFileSync(join(salida, "individual.pdf"), Buffer.from(await individual.blob.arrayBuffer()));
writeFileSync(join(salida, "comparativo.pdf"), Buffer.from(await comparativo.blob.arrayBuffer()));
out.descarga = {
  individual: { tipo: individual.blob.type, bytes: individual.blob.size, archivo: individual.enlaces[0].download },
  comparativo: { tipo: comparativo.blob.type, bytes: comparativo.blob.size, archivo: comparativo.enlaces[0].download },
};
const fallo = async (cliente, ruta, params) => {
  const r = await rec(descargar(cliente, ruta, params, "x.pdf"));
  return r.error ? { http: r.error.status, codigo: r.error.code } : "descargó";
};
out.descarga_errores = {
  sin_token: await fallo(sinToken, f.rutaPdfDetalle(A), { periodo: 2020 }),
  sin_registro: await fallo(sinRegistro, f.rutaPdfDetalle(A), { periodo: 2020 }),
  inexistente: await fallo(ok, f.rutaPdfDetalle("999999999"), { periodo: 2020 }),
  periodo: await fallo(ok, f.rutaPdfDetalle(A), { periodo: 1999 }),
  mismas: await fallo(ok, f.rutaPdfComparacion(), { localidad_a: A, localidad_b: A, periodo: 2020 }),
  periodo_ausente: await rec(descargar(ok, f.rutaPdfDetalle(A), {}, "x.pdf")).then((r) => r.error?.name ?? "descargó"),
};
console.log(JSON.stringify(out));
