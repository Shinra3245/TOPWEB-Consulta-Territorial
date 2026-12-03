// Administración de localidades, indicadores y fuentes (T11b): rutas, cuerpos y validación de lo que devuelve la API.
// Igual que en admin.mjs: el cliente solo convierte lo escrito al JSON del contrato (docs/contratos/openapi-v1.yaml);
// las reglas de negocio (longitudes, rangos, fecha futura, duplicados, referencias) las valida el SERVIDOR y su
// respuesta (401/403/404/409/422) es lo que se muestra. Nada se inventa: las listas salen de GET /localidades,
// /indicadores y /fuentes.
import { APIError } from "../services/api.mjs";

const texto = (v) => typeof v === "string" && v.trim() !== "";
const invalida = (d) => new APIError(`La API devolvió datos que no cumplen el contrato (${d}).`, "INVALID_RESPONSE", 200);
const NUMERO = /^-?\d+(\.\d+)?$/;
const aNumero = (t) => (NUMERO.test(t.trim()) ? Number(t.trim()) : t);
const nuloSiVacio = (t) => (t.trim() === "" ? null : t.trim());

// `campo` es el nombre del campo en el cuerpo JSON; `clave` marca el identificador (se bloquea al editar).
export const ENTIDADES = {
  localidades: {
    singular: "localidad", plural: "localidades", ruta: "/admin/localidades", lectura: "/localidades", lista: "localidades",
    clave: "clave_oficial", nombre: (i) => `${i.nombre} · ${i.clave_oficial}`,
    campos: [
      { campo: "clave_oficial", etiqueta: "Clave oficial (CVEGEO, 9 dígitos)", clave: true, ayuda: "Texto de 9 dígitos; se conservan los ceros a la izquierda." },
      { campo: "nombre", etiqueta: "Nombre" },
      { campo: "municipio", etiqueta: "Municipio" },
      { campo: "latitud", etiqueta: "Latitud", opcional: true, numerico: true, ayuda: "Opcional. Latitud y longitud van siempre juntas." },
      { campo: "longitud", etiqueta: "Longitud", opcional: true, numerico: true },
    ],
  },
  indicadores: {
    singular: "indicador", plural: "indicadores", ruta: "/admin/indicadores", lectura: "/indicadores", lista: "indicadores",
    clave: "clave", nombre: (i) => i.clave,
    campos: [
      { campo: "clave", etiqueta: "Clave", clave: true },
      { campo: "descripcion", etiqueta: "Descripción", largo: true },
      { campo: "unidad", etiqueta: "Unidad" },
      { campo: "universo", etiqueta: "Universo", largo: true, ayuda: "Población o vivienda a la que se refiere; los valores de universos distintos no se mezclan." },
    ],
  },
  fuentes: {
    singular: "fuente", plural: "fuentes", ruta: "/admin/fuentes", lectura: "/fuentes", lista: "fuentes",
    clave: "codigo", nombre: (i) => i.codigo,
    campos: [
      { campo: "codigo", etiqueta: "Código", clave: true },
      { campo: "institucion", etiqueta: "Institución" },
      { campo: "titulo", etiqueta: "Título" },
      { campo: "enlace", etiqueta: "Enlace", opcional: true, ayuda: "Opcional. Solo se vuelve hipervínculo si es http o https." },
      { campo: "edicion", etiqueta: "Edición", opcional: true },
      { campo: "fecha_consulta", etiqueta: "Fecha de consulta", fecha: true, ayuda: "Fecha real de consulta (AAAA-MM-DD); el servidor rechaza fechas futuras." },
    ],
  },
};

export const TIPOS = Object.keys(ENTIDADES);
export const formularioVacio = (tipo) => Object.fromEntries(ENTIDADES[tipo].campos.map((c) => [c.campo, ""]));
export const rutaCatalogo = (tipo, clave) => `${ENTIDADES[tipo].ruta}/${encodeURIComponent(clave)}`;

export function formularioDeItem(tipo, item) {
  return Object.fromEntries(ENTIDADES[tipo].campos.map((c) => [c.campo, item[c.campo] === null || item[c.campo] === undefined ? "" : String(item[c.campo])]));
}

function valorDeCampo(def, bruto) {
  if (def.opcional) {
    const v = nuloSiVacio(bruto);
    return v !== null && def.numerico ? aNumero(v) : v;
  }
  return bruto.trim();
}

// Alta: POST. Lo vacío requerido se envía como texto vacío y el servidor responde 422 por campo.
export function construirAltaCatalogo(tipo, f) {
  return { cuerpo: Object.fromEntries(ENTIDADES[tipo].campos.map((def) => [def.campo, valorDeCampo(def, f[def.campo] ?? "")])) };
}

// Cambio: PATCH solo con lo que cambió respecto de lo que el servidor devolvió. El contrato no admite null en los
// campos de texto (solo en el par de coordenadas), así que vaciar un opcional ya guardado se avisa en el campo.
export function construirCambioCatalogo(tipo, f, original) {
  const def = ENTIDADES[tipo];
  const cuerpo = {};
  const errores = {};
  const previo = formularioDeItem(tipo, original);
  for (const c of def.campos) {
    if (c.clave || (f[c.campo] ?? "") === previo[c.campo]) continue;
    const v = valorDeCampo(c, f[c.campo] ?? "");
    if (v === null && tipo !== "localidades") {
      errores[c.campo] = "El servidor no permite dejar vacío un valor ya guardado; escribe uno nuevo.";
    } else cuerpo[c.campo] = v;
  }
  if (tipo === "localidades" && ("latitud" in cuerpo || "longitud" in cuerpo)) {
    // El contrato exige el par completo.
    for (const c of ["latitud", "longitud"]) if (!(c in cuerpo)) cuerpo[c] = valorDeCampo(def.campos.find((x) => x.campo === c), f[c] ?? "");
  }
  if (Object.keys(errores).length) return { errores };
  if (Object.keys(cuerpo).length === 0) return { errores: { _general: "No hay cambios que enviar: modifica al menos un campo." } };
  return { cuerpo };
}

const ESQUEMA = {
  localidades: (i) => /^\d{9}$/.test(i.clave_oficial ?? "") && texto(i.nombre) && texto(i.municipio),
  indicadores: (i) => texto(i.clave) && texto(i.descripcion) && texto(i.unidad) && texto(i.universo),
  fuentes: (i) => texto(i.codigo) && texto(i.institucion) && texto(i.titulo),
};

// Una lista que no cumple el contrato no se muestra como si lo cumpliera.
export function validarLista(tipo, cuerpo) {
  const lista = cuerpo?.[ENTIDADES[tipo].lista];
  if (!Array.isArray(lista)) throw invalida(`falta la lista de ${ENTIDADES[tipo].plural}`);
  for (const i of lista) if (!i || typeof i !== "object" || !ESQUEMA[tipo](i)) throw invalida(`un elemento de ${ENTIDADES[tipo].plural}`);
  return lista;
}

// Respuesta de alta/cambio: el elemento guardado.
export function validarItem(tipo, cuerpo) {
  if (!cuerpo || typeof cuerpo !== "object" || !ESQUEMA[tipo](cuerpo)) throw invalida(`${ENTIDADES[tipo].singular} guardada`);
  return cuerpo;
}
