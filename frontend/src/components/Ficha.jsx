import React, { useEffect, useMemo, useRef, useState } from "react";
import { Download } from "lucide-react";
import { Button, ErrorNotice, Notice } from "./UI";
import { GeoPulse } from "./GeoPulse";
import { useAuth } from "../context/AuthContext";
import { claveDeSesion } from "../hooks/gestorConsulta.mjs";
import { useFicha } from "../hooks/useFicha";
import { crearCliente } from "../services/clienteAutenticado.mjs";
import { descargarFicha } from "../services/archivos.mjs";
import { observacionesParaTabla } from "../utils/seleccion.mjs";
import {
  PERIODO,
  nombrePdfComparacion,
  nombrePdfDetalle,
  rutaComparacion,
  rutaDetalle,
  rutaPdfComparacion,
  rutaPdfDetalle,
  validarComparacion,
  validarDetalle,
} from "../utils/ficha.mjs";

const MENSAJES = {
  no_encontrada: "La localidad ya no existe en el catálogo de la API.",
  periodo_sin_datos: `La API no tiene observaciones para el periodo ${PERIODO}.`,
  comparacion_invalida: "Las localidades A y B deben ser distintas.",
  forbidden: "La cuenta actual no tiene permiso para consultar este recurso. Solicita acceso al equipo.",
  not_configured: "La API todavía no está configurada para esta consulta.",
  dependency_unavailable: "La base de datos de la API no está disponible. Inténtalo de nuevo más tarde.",
  auth_required: "Tu sesión no es válida. Inicia sesión de nuevo.",
};

// Estados que no son datos: sin sesión, cargando y errores reales de la API.
function EstadoFicha({ ficha, titulo }) {
  if (!ficha.autenticada) {
    return <Notice tone="warning" role="status">Inicia sesión para ver las observaciones. <a className="access-secondary" href="#/acceso">Iniciar sesión</a></Notice>;
  }
  if (ficha.fase === "cargando" || ficha.fase === "inactiva") return <GeoPulse title="Cargando observaciones…" delay={300} />;
  if (ficha.fase === "error") {
    const { estado, mensaje } = ficha.error;
    const reintentable = ["error", "dependency_unavailable", "not_configured"].includes(estado);
    if (["no_encontrada", "periodo_sin_datos", "comparacion_invalida", "forbidden", "auth_required"].includes(estado)) {
      return <Notice tone="warning" role="status">{MENSAJES[estado]}{estado === "auth_required" && <> <a className="access-secondary" href="#/acceso">Iniciar sesión</a></>}</Notice>;
    }
    return <ErrorNotice titulo={titulo} error={MENSAJES[estado] ?? mensaje} reintentar={reintentable ? ficha.reintentar : undefined} />;
  }
  return null;
}

// Un valor 0 es un valor; cualquier otro estado se muestra con su etiqueta, sin número.
function Valor({ o }) {
  const [fila] = observacionesParaTabla([o]);
  return (
    <>
      <strong className="obs-valor">{fila.conteo}</strong>
      <span className="obs-estado">{o.estado}</span>
    </>
  );
}

function Fuentes({ fuentes }) {
  if (!fuentes.length) return <p className="muted">No hay fuentes: no existen observaciones para citar.</p>;
  return (
    <ul className="ficha-fuentes">
      {fuentes.map((f) => (
        <li key={f.codigo}>
          <strong>{f.codigo}</strong> · {f.institucion}. {f.titulo}.
          {f.edicion ? ` Edición: ${f.edicion}.` : ""} Fecha de consulta: {f.fecha_consulta || "sin dato"}.
          {f.enlace ? <> <a href={f.enlace} rel="noreferrer noopener" target="_blank">Enlace</a></> : null}
        </li>
      ))}
    </ul>
  );
}

// Descarga del PDF con Bearer (fetch autenticado, no un enlace directo). El cliente valida el tipo
// y la firma %PDF- antes de entregar el archivo; un error de la API se muestra tal cual, nunca se
// guarda como PDF.
export function BotonFicha({ ruta, parametros, nombre, etiqueta, deshabilitado = false }) {
  const { estado: estadoSesion, usuario, obtenerToken } = useAuth();
  const clave = claveDeSesion(estadoSesion, usuario);
  const [estado, setEstado] = useState({ fase: "reposo", clave });
  const control = useRef(null);
  const vigente = estado.clave === clave ? estado : { fase: "reposo", clave };

  // Cambiar de sesión o salir cancela la descarga en curso y borra su mensaje.
  useEffect(() => () => control.current?.abort(), [clave]);

  async function descargar() {
    control.current?.abort();
    const controller = (control.current = new AbortController());
    setEstado({ fase: "descargando", clave });
    try {
      await descargarFicha(crearCliente(obtenerToken), ruta, parametros, nombre, controller.signal);
      if (!controller.signal.aborted) setEstado({ fase: "listo", clave });
    } catch (error) {
      if (controller.signal.aborted) return;
      setEstado({ fase: "error", clave, mensaje: mensajeDeDescarga(error) });
    }
  }

  const bloqueado = deshabilitado || estadoSesion !== "autenticada";
  return (
    <div className="ficha-descarga">
      <Button variant="outline" icon={Download} loading={vigente.fase === "descargando"} disabled={bloqueado} onClick={descargar}>
        {etiqueta}
      </Button>
      <div role="status" aria-live="polite" className="ficha-descarga-estado">
        {vigente.fase === "descargando" && "Preparando el PDF…"}
        {vigente.fase === "listo" && `PDF descargado: ${nombre}`}
      </div>
      {vigente.fase === "error" && <div role="alert" className="ficha-descarga-error">{vigente.mensaje}</div>}
    </div>
  );
}

function mensajeDeDescarga(error) {
  if (error?.status === 401) return "Tu sesión no es válida. Inicia sesión de nuevo.";
  if (error?.status === 403) return "Tu cuenta no tiene permiso para descargar la ficha.";
  if (error?.status === 404) return "No se encontró la localidad o el periodo; no se generó el PDF.";
  if (error?.code === "INVALID_RESPONSE") return "El servidor no devolvió un PDF válido; no se guardó ningún archivo.";
  if (error?.status === 0) return "No se pudo conectar con la API. Inténtalo de nuevo.";
  return error?.message || "No se pudo descargar la ficha.";
}

export function FichaLocalidad({ cvegeo }) {
  const objetivo = useMemo(
    () => ({ ruta: rutaDetalle(cvegeo), validar: (c) => validarDetalle(c, cvegeo) }),
    [cvegeo],
  );
  const ficha = useFicha(objetivo);
  const d = ficha.fase === "ok" ? ficha.datos : null;
  const filas = d ? d.observaciones : [];
  return (
    <section aria-labelledby={`obs-${cvegeo}`} className="ficha-obs" aria-busy={ficha.fase === "cargando"}>
      <h3 id={`obs-${cvegeo}`}>Observaciones · periodo {PERIODO}</h3>
      <EstadoFicha ficha={ficha} titulo="No se pudieron cargar las observaciones" />
      {d && (
        <>
          {filas.length === 0 ? (
            <Notice tone="warning" role="status">Esta localidad no tiene observaciones registradas para {PERIODO}. No se muestran valores.</Notice>
          ) : (
            <div className="table-scroll" tabIndex={0} role="region" aria-label="Observaciones de la localidad">
              <table className="comparison-table ficha-tabla" role="table">
                <caption className="sr-only">Observaciones de {d.localidad.nombre}, periodo {PERIODO}</caption>
                <thead role="rowgroup">
                  <tr role="row">
                    <th scope="col" role="columnheader">Indicador</th><th scope="col" role="columnheader">Valor</th><th scope="col" role="columnheader">Unidad</th>
                    <th scope="col" role="columnheader">Universo</th><th scope="col" role="columnheader">Fuente</th><th scope="col" role="columnheader">Nota</th>
                  </tr>
                </thead>
                <tbody role="rowgroup">
                  {filas.map((o) => (
                    <tr key={o.indicador} role="row">
                      <th scope="row" role="rowheader">{o.indicador}</th>
                      <td role="cell" data-label="Valor"><Valor o={o} /></td>
                      <td role="cell" data-label="Unidad">{o.unidad}</td>
                      <td role="cell" data-label="Universo">{o.universo}</td>
                      <td role="cell" data-label="Fuente">{o.fuente}</td>
                      <td role="cell" data-label="Nota">{o.nota || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="comparison-footnote">El periodo es el año de los datos. Los indicadores sin observación no aparecen aquí; la ficha PDF los lista como «Sin observación registrada». No se calculan porcentajes entre universos.</p>
          <h4>Fuentes</h4>
          <Fuentes fuentes={d.fuentes} />
        </>
      )}
      <BotonFicha
        ruta={rutaPdfDetalle(cvegeo)}
        parametros={{ periodo: PERIODO }}
        nombre={nombrePdfDetalle(cvegeo)}
        etiqueta="Descargar ficha PDF"
      />
    </section>
  );
}

function CeldaLado({ o }) {
  if (!o) return <span className="obs-faltante">Sin observación registrada</span>;
  return (
    <>
      <Valor o={o} />
      <span className="obs-fuente">Fuente: {o.fuente}</span>
      {o.nota && <span className="obs-nota">Nota: {o.nota}</span>}
    </>
  );
}

export function FichaComparacion({ a, b }) {
  const objetivo = useMemo(
    () => ({ ruta: rutaComparacion(a.clave_oficial, b.clave_oficial), validar: (c) => validarComparacion(c, a.clave_oficial, b.clave_oficial) }),
    [a.clave_oficial, b.clave_oficial],
  );
  const ficha = useFicha(objetivo);
  const d = ficha.fase === "ok" ? ficha.datos : null;
  return (
    <div aria-busy={ficha.fase === "cargando"}>
      <EstadoFicha ficha={ficha} titulo="No se pudo cargar la comparación" />
      {d && (
        <>
          {d.indicadores.length === 0 ? (
            <Notice tone="warning" role="status">La API no tiene indicadores registrados. No se muestran valores.</Notice>
          ) : (
            <div className="table-scroll" tabIndex={0} role="region" aria-label="Tabla de observaciones comparativas">
              <table className="comparison-table ficha-tabla" role="table">
                <caption className="sr-only">Observaciones de {d.localidadA.nombre} y {d.localidadB.nombre}, periodo {PERIODO}</caption>
                <thead role="rowgroup">
                  <tr role="row">
                    <th scope="col" role="columnheader">Indicador</th><th scope="col" role="columnheader">Unidad</th><th scope="col" role="columnheader">Universo</th>
                    <th scope="col" role="columnheader">A · {d.localidadA.nombre}</th><th scope="col" role="columnheader">B · {d.localidadB.nombre}</th>
                  </tr>
                </thead>
                <tbody role="rowgroup">
                  {d.indicadores.map(({ indicador, a: oa, b: ob }) => (
                    <tr key={indicador.clave} role="row">
                      <th scope="row" role="rowheader">{indicador.clave}<span className="obs-nota">{indicador.descripcion}</span></th>
                      <td role="cell" data-label="Unidad">{indicador.unidad}</td>
                      <td role="cell" data-label="Universo">{indicador.universo}</td>
                      <td role="cell" data-label={`A · ${d.localidadA.nombre}`}><CeldaLado o={oa} /></td>
                      <td role="cell" data-label={`B · ${d.localidadB.nombre}`}><CeldaLado o={ob} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <h4>Fuentes</h4>
          <Fuentes fuentes={d.fuentes} />
        </>
      )}
      <BotonFicha
        ruta={rutaPdfComparacion()}
        parametros={{ localidad_a: a.clave_oficial, localidad_b: b.clave_oficial, periodo: PERIODO }}
        nombre={nombrePdfComparacion(a.clave_oficial, b.clave_oficial)}
        etiqueta="Descargar ficha comparativa PDF"
      />
    </div>
  );
}
