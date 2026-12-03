// T11b: módulos REALES de la interfaz (catálogos administrables) contra la API. Tokens SIMULADOS; sin Firebase real.
// Uso: node admin_catalogos_t11b.mjs <frontendDir> <baseUrl> <tokenAdmin> <tokenConsulta> <tokenSinRegistro>
import { pathToFileURL } from "node:url";
import { join } from "node:path";

const [, , frontendDir, base, tokAdmin, tokConsulta, tokSin] = process.argv;
const imp = (rel) => import(pathToFileURL(join(frontendDir, "src", rel)).href);
const { crearCliente } = await imp("services/clienteAutenticado.mjs");
const m = await imp("utils/adminCatalogos.mjs");
const { enlaceSeguro } = await imp("utils/ficha.mjs");
const { crearGestorOperacion } = await imp("hooks/gestorOperacion.mjs");

const fetchImpl = (u, o) => fetch(base + u, o);
const gestor = () => crearGestorOperacion({ crearCliente: (t) => crearCliente(t, fetchImpl) });
async function correr(token, operacion, clave = "autenticada:u-a") {
  const g = gestor();
  g.cambiarSesion(clave);
  await g.ejecutar({ clave, obtenerToken: async () => token, operacion });
  const e = g.obtener();
  g.detener();
  return e;
}
const res = (e) => (e.fase === "ok" ? { fase: "ok" } : { fase: e.fase, tipo: e.error?.tipo, status: e.error?.status, campos: e.error?.campos && Object.keys(e.error.campos).length ? Object.keys(e.error.campos).sort() : undefined });
const lista = (tipo, token = tokAdmin) => correr(token, (c, s) => c(m.ENTIDADES[tipo].lectura, { signal: s }).then((x) => m.validarLista(tipo, x)));
const post = (tipo, f, token = tokAdmin) => correr(token, (c, s) => c(m.ENTIDADES[tipo].ruta, { method: "POST", body: m.construirAltaCatalogo(tipo, f).cuerpo, signal: s }).then((x) => m.validarItem(tipo, x)));
const patch = (tipo, clave, cuerpo, token = tokAdmin) => correr(token, (c, s) => c(m.rutaCatalogo(tipo, clave), { method: "PATCH", body: cuerpo, signal: s }).then((x) => m.validarItem(tipo, x)));
const del = (tipo, clave, token = tokAdmin) => correr(token, (c, s) => c(m.rutaCatalogo(tipo, clave), { method: "DELETE", signal: s }));
const claves = (e, tipo) => e.resultado.map((i) => i[m.ENTIDADES[tipo].clave]);
const out = {};

// --- GET /indicadores (nuevo): contrato, sin token, consulta puede leer, nada inventado
const inds0 = await lista("indicadores");
out.indicadores_iniciales = { fase: inds0.fase, claves: inds0.resultado && claves(inds0, "indicadores") };
out.indicadores_consulta = res(await lista("indicadores", tokConsulta));
const sinRed = crearGestorOperacion({ crearCliente: (t) => crearCliente(t, () => { throw new Error("no debe haber red"); }) });
sinRed.cambiarSesion("sin_sesion:");
await sinRed.ejecutar({ clave: "sin_sesion:", obtenerToken: async () => null, operacion: (c, s) => c("/indicadores", { signal: s }) });
out.indicadores_sin_token = res(sinRed.obtener());
const locs0 = await lista("localidades"); const fuentes0 = await lista("fuentes");
const CV = locs0.resultado[0].clave_oficial;

// --- indicadores: alta, 409, 422, cambio, baja
out.ind_alta = res(await post("indicadores", { clave: "IND_NUEVO", descripcion: "Nuevo", unidad: "persona", universo: "Universo nuevo" }));
out.ind_dup = res(await post("indicadores", { clave: "IND_NUEVO", descripcion: "x", unidad: "u", universo: "U" }));
out.ind_422 = res(await post("indicadores", { clave: "IND_X", descripcion: "", unidad: "u", universo: "" }));
out.ind_lista = claves(await lista("indicadores"), "indicadores");
const orig = (await lista("indicadores")).resultado.find((i) => i.clave === "IND_NUEVO");
const camb = m.construirCambioCatalogo("indicadores", { ...m.formularioDeItem("indicadores", orig), unidad: "viviendas" }, orig);
out.ind_cambio_cuerpo = camb.cuerpo;
out.ind_cambio = res(await patch("indicadores", "IND_NUEVO", camb.cuerpo));
out.ind_cambio_leido = (await lista("indicadores")).resultado.find((i) => i.clave === "IND_NUEVO").unidad;
out.ind_borrar_con_obs_409 = res(await del("indicadores", "POBTOT"));
out.ind_baja = res(await del("indicadores", "IND_NUEVO"));
out.ind_baja_404 = res(await del("indicadores", "IND_NUEVO"));
out.ind_tras_baja = claves(await lista("indicadores"), "indicadores");

// --- fuentes: alta con enlace peligroso (se guarda como texto, nunca hipervínculo), 422 fecha futura, 409, cambio, baja
const fv = { codigo: "F_T11B", institucion: "Inst", titulo: "Título", enlace: "javascript:alert(1)", edicion: "", fecha_consulta: "2026-01-02" };
out.fue_alta = res(await post("fuentes", fv));
const fl = (await lista("fuentes")).resultado.find((x) => x.codigo === "F_T11B");
out.fue_enlace = { guardado: fl.enlace, hipervinculo: enlaceSeguro(fl.enlace), https: enlaceSeguro("https://www.inegi.org.mx/x") };
const fut = await correr(tokAdmin, (c, s) => c("/admin/fuentes", { method: "POST", body: m.construirAltaCatalogo("fuentes", { ...fv, codigo: "F_FUT", fecha_consulta: "2999-01-01" }).cuerpo, signal: s }));
out.fue_futura_422 = res(fut);
out.fue_futura_mensaje = fut.error?.campos?.body ?? Object.values(fut.error?.campos ?? {})[0];
out.fue_dup = res(await post("fuentes", fv));
const cf = m.construirCambioCatalogo("fuentes", { ...m.formularioDeItem("fuentes", fl), enlace: "https://www.inegi.org.mx/" }, fl);
out.fue_cambio = res(await patch("fuentes", "F_T11B", cf.cuerpo));
out.fue_vaciar_enlace_local = Object.keys(m.construirCambioCatalogo("fuentes", { ...m.formularioDeItem("fuentes", { ...fl, enlace: "https://x.mx" }), enlace: "" }, { ...fl, enlace: "https://x.mx" }).errores ?? {});
out.fue_borrar_con_obs_409 = res(await del("fuentes", fuentes0.resultado[0].codigo));
out.fue_baja = res(await del("fuentes", "F_T11B"));

// --- localidades: alta con ceros a la izquierda, 422 por campo, 409, cambio de coordenadas (par/null), baja y 409 con observaciones
const lv = { clave_oficial: "001000001", nombre: "Nueva Ficticia", municipio: "Celaya", latitud: "20.5", longitud: "-100.8" };
out.loc_alta = res(await post("localidades", lv));
const nueva = (await lista("localidades")).resultado.find((l) => l.clave_oficial === "001000001");
out.loc_nueva = { clave: nueva?.clave_oficial, tipo: typeof nueva?.clave_oficial, lat: nueva?.latitud };
out.loc_422 = res(await post("localidades", { ...lv, clave_oficial: "12", latitud: "95", longitud: "" }));
out.loc_dup = res(await post("localidades", lv));
const cl = m.construirCambioCatalogo("localidades", { ...m.formularioDeItem("localidades", nueva), latitud: "", longitud: "" }, nueva);
out.loc_cambio_cuerpo = cl.cuerpo;
out.loc_cambio = res(await patch("localidades", "001000001", cl.cuerpo));
const sinCoord = (await lista("localidades")).resultado.find((l) => l.clave_oficial === "001000001");
out.loc_sin_coord = [sinCoord.latitud, sinCoord.longitud];
out.loc_solo_una_422 = res(await patch("localidades", "001000001", { latitud: 20 }));
out.loc_borrar_con_obs_409 = res(await del("localidades", CV));
out.loc_baja = res(await del("localidades", "001000001"));
out.loc_baja_404 = res(await del("localidades", "001000001"));

// --- permisos: consulta y sin registro reciben 403 en cada entidad; sin token no hay red
out.consulta_403 = [res(await post("localidades", lv, tokConsulta)).status, res(await post("indicadores", { clave: "Z", descripcion: "d", unidad: "u", universo: "U" }, tokConsulta)).status, res(await del("fuentes", "X", tokConsulta)).status];
out.sin_registro_403 = res(await patch("indicadores", "POBTOT", { unidad: "x" }, tokSin));
const sg = crearGestorOperacion({ crearCliente: (t) => crearCliente(t, () => { throw new Error("no debe haber red"); }) });
sg.cambiarSesion("sin_sesion:");
await sg.ejecutar({ clave: "sin_sesion:", obtenerToken: async () => null, operacion: (c, s) => c("/admin/fuentes", { method: "POST", body: {}, signal: s }) });
out.sin_token_401 = res(sg.obtener());

// --- datos de la sesión anterior: la lista de un usuario no reaparece al salir
const g = gestor();
g.cambiarSesion("autenticada:u-a");
await g.ejecutar({ clave: "autenticada:u-a", obtenerToken: async () => tokAdmin, operacion: (c, s) => c("/fuentes", { signal: s }).then((x) => m.validarLista("fuentes", x)) });
const antes = g.obtener().fase;
g.cambiarSesion("sin_sesion:");
out.salida = { antes, despues: g.obtener() };
console.log(JSON.stringify(out));
