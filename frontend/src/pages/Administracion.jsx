import React, { useEffect, useRef, useState } from "react";
import { Button, Notice } from "../components/UI";
import { useAuth } from "../context/AuthContext";
import { claveDeSesion } from "../hooks/gestorConsulta.mjs";
import { useOperacion } from "../hooks/useOperacion";
import { useCatalogo } from "../hooks/useCatalogo";
import { importarCsv } from "../services/archivos.mjs";
import { CatalogosAdmin } from "./AdminCatalogos";
import {
  CAMPO_ARCHIVO, ESTADOS, FORMULARIO_VACIO, RUTA_IMPORTACION, RUTA_OBSERVACIONES, claveNatural, construirAlta,
  construirCambio, formularioDesdeDetalle, identidadObservacion, rutaObservacion, validarObservacionAdmin, validarResultadoImportacion,
} from "../utils/admin.mjs";
import { PERIODO, rutaDetalle } from "../utils/ficha.mjs";

const CAMPOS = ["localidad", "indicador", "periodo", "valor", "estado", "fuente", "nota"];

// Mensaje general de un error del servidor (401/403/409/503…). Se enfoca al aparecer para lectores de pantalla.
function ErrorGeneral({ error }) {
  const ref = useRef(null);
  useEffect(() => { ref.current?.focus(); }, [error]);
  if (!error) return null;
  const otros = Object.entries(error.campos ?? {}).filter(([c]) => !CAMPOS.includes(c));
  return (
    <div className="error-box" role="alert" tabIndex={-1} ref={ref}>
      <div>
        <strong>{error.tipo === "prohibido" ? "Sin permiso de administración" : error.tipo === "sesion" ? "Sesión no válida" : "No se pudo completar la acción"}</strong>
        <p>{error.mensaje}</p>
        {otros.length > 0 && <ul>{otros.map(([c, m]) => <li key={c}>{m}</li>)}</ul>}
      </div>
    </div>
  );
}

function Campo({ id, etiqueta, error, children }) {
  return (
    <div className="prototype-field campo-admin">
      <label htmlFor={id}>{etiqueta}</label>
      {children}
      {error && <span id={`${id}-error`} className="campo-error">{error}</span>}
    </div>
  );
}

function FormularioObservacion({ localidades, indicadores, fuentes }) {
  const [f, setF] = useState(FORMULARIO_VACIO);
  const [locales, setLocales] = useState({});
  const [confirmando, setConfirmando] = useState(null);
  const [accion, setAccion] = useState(null);
  const op = useOperacion();
  const carga = useOperacion();
  const set = (campo) => (e) => {
    setF((x) => ({ ...x, [campo]: e.target.value }));
    setLocales((x) => ({ ...x, [campo]: undefined }));
    if (["localidad", "indicador", "periodo"].includes(campo)) setConfirmando(null);
  };
  const errorDe = (c) => locales[c] ?? op.error?.campos?.[c] ?? carga.error?.campos?.[c];
  const propiedades = (c) => ({ id: `obs-${c}`, "aria-invalid": errorDe(c) ? true : undefined, "aria-describedby": errorDe(c) ? `obs-${c}-error` : undefined });

  // Una observación leída del servidor llena el formulario (una sola vez por lectura).
  const rellenado = useRef(null);
  useEffect(() => {
    if (carga.fase === "ok" && carga.resultado && rellenado.current !== carga.resultado) {
      rellenado.current = carga.resultado;
      setF(carga.resultado);
    }
  }, [carga.fase, carga.resultado]);

  function enviar(tipo) {
    setConfirmando(null);
    setAccion(tipo);
    const construir = tipo === "crear" ? construirAlta(f) : construirCambio(f);
    if (construir.errores) { setLocales(construir.errores); return; }
    setLocales({});
    const { cuerpo } = construir;
    op.ejecutar((cliente, signal) =>
      tipo === "crear"
        ? cliente(RUTA_OBSERVACIONES, { method: "POST", body: cuerpo, signal }).then(validarObservacionAdmin)
        : cliente(rutaObservacion(f.localidad, f.indicador.trim(), f.periodo.trim()), { method: "PATCH", body: cuerpo, signal }).then(validarObservacionAdmin));
  }
  function eliminar() {
    if (!confirmando) return;
    setAccion("eliminar");
    const clave = confirmando;
    setConfirmando(null);
    op.ejecutar((cliente, signal) =>
      cliente(rutaObservacion(clave.localidad, clave.indicador, clave.periodo), { method: "DELETE", signal }).then(() => ({ eliminada: true })));
  }
  function solicitarEliminacion() {
    const { clave, errores } = identidadObservacion(f);
    if (errores) { setLocales(errores); return; }
    setLocales({});
    setConfirmando(clave);
  }
  function cargar() {
    const errores = claveNatural(f);
    if (Object.keys(errores).length) { setLocales(errores); return; }
    setLocales({});
    carga.ejecutar(async (cliente, signal) => {
      const cuerpo = await cliente(rutaDetalle(f.localidad, f.periodo.trim()), { signal });
      const formulario = formularioDesdeDetalle(cuerpo, f.localidad, f.indicador, Number(f.periodo));
      if (!formulario) throw Object.assign(new Error("La localidad no tiene esa observación en el servidor."), { status: 404, noExiste: true });
      return formulario;
    });
  }

  const enviando = op.fase === "enviando";
  const r = op.fase === "ok" ? op.resultado : null;
  return (
    <section className="prototype-card" aria-labelledby="admin-obs-titulo">
      <p className="eyebrow"><span />Observaciones · escritura en el servidor</p>
      <h2 id="admin-obs-titulo">Crear, modificar o eliminar una observación</h2>
      <Notice role="status">
        Esta pantalla no determina tu rol: el servidor autoriza cada acción y, si tu cuenta no es administradora, responde 403 y no se guarda nada.
        Una sola fila por localidad, indicador y periodo; el servidor valida cada dato.
      </Notice>
      <form className="prototype-form" onSubmit={(e) => { e.preventDefault(); enviar("crear"); }} noValidate>
        <Campo id="obs-localidad" etiqueta="Localidad" error={errorDe("localidad")}>
          <select {...propiedades("localidad")} value={f.localidad} onChange={set("localidad")}>
            <option value="">Selecciona una localidad</option>
            {localidades.map((l) => <option key={l.clave_oficial} value={l.clave_oficial}>{l.nombre} · {l.clave_oficial}</option>)}
          </select>
        </Campo>
        <Campo id="obs-indicador" etiqueta="Indicador (clave)" error={errorDe("indicador")}>
          <input {...propiedades("indicador")} value={f.indicador} onChange={set("indicador")} maxLength={50} placeholder="Ej. POBTOT" autoComplete="off" list="obs-indicadores" />
          <datalist id="obs-indicadores">{indicadores.map((i) => <option key={i.clave} value={i.clave}>{i.unidad}</option>)}</datalist>
        </Campo>
        <Campo id="obs-periodo" etiqueta="Periodo (año de los datos)" error={errorDe("periodo")}>
          <input {...propiedades("periodo")} value={f.periodo} onChange={set("periodo")} inputMode="numeric" placeholder="Entre 1900 y 2100" />
        </Campo>
        <Campo id="obs-valor" etiqueta="Valor" error={errorDe("valor")}>
          <input {...propiedades("valor")} value={f.valor} onChange={set("valor")} inputMode="numeric" placeholder="Entero; vacío si el estado no es DISPONIBLE" />
        </Campo>
        <Campo id="obs-estado" etiqueta="Estado" error={errorDe("estado")}>
          <select {...propiedades("estado")} value={f.estado} onChange={set("estado")}>
            {ESTADOS.map(({ valor, texto }) => <option key={valor} value={valor}>{texto}</option>)}
          </select>
        </Campo>
        <Campo id="obs-fuente" etiqueta="Fuente (código)" error={errorDe("fuente")}>
          <input {...propiedades("fuente")} value={f.fuente} onChange={set("fuente")} maxLength={100} placeholder="Código de una fuente existente" autoComplete="off" list="obs-fuentes" />
          <datalist id="obs-fuentes">{fuentes.map((x) => <option key={x.codigo} value={x.codigo}>{x.titulo}</option>)}</datalist>
        </Campo>
        <Campo id="obs-nota" etiqueta="Nota (obligatoria si no es DISPONIBLE)" error={errorDe("nota")}>
          <textarea {...propiedades("nota")} value={f.nota} onChange={set("nota")} rows={3} />
        </Campo>
        <div className="prototype-actions admin-acciones">
          <Button type="submit" loading={enviando && accion === "crear"} disabled={enviando || !op.autenticada}>Crear observación</Button>
          <Button type="button" variant="outline" onClick={() => enviar("modificar")} disabled={enviando || !op.autenticada}>Guardar cambios</Button>
          <Button type="button" variant="outline" onClick={cargar} loading={carga.fase === "enviando"} disabled={enviando || !op.autenticada}>Cargar la existente</Button>
          {!confirmando
            ? <Button type="button" variant="outline" onClick={solicitarEliminacion} disabled={enviando || !op.autenticada}>Eliminar…</Button>
            : (
              <span className="admin-confirmar" role="group" aria-label={`Confirmar eliminación de ${confirmando.localidad} ${confirmando.indicador} ${confirmando.periodo}`}>
                <span>Se eliminará {localidades.find((l) => l.clave_oficial === confirmando.localidad)?.nombre ?? confirmando.localidad} · {confirmando.indicador} · {confirmando.periodo}.</span>
                <Button type="button" onClick={eliminar}>Confirmar eliminación</Button>
                <Button type="button" variant="outline" onClick={() => setConfirmando(null)}>Cancelar</Button>
              </span>
            )}
        </div>
      </form>
      <div aria-live="polite" className="admin-estado">
        {enviando && "Enviando al servidor…"}
        {carga.fase === "enviando" && "Leyendo la observación…"}
      </div>
      <ErrorGeneral error={op.fase === "error" ? op.error : null} />
      {carga.fase === "error" && (
        <Notice tone="warning" role="alert">{carga.error.mensaje}</Notice>
      )}
      {r && (
        <div role="status" className="admin-ok">
          {r.eliminada
            ? <strong>Observación eliminada en el servidor.</strong>
            : <><strong>Guardado en el servidor.</strong> {r.localidad} · {r.indicador} · {r.periodo} · estado {r.estado} · valor {r.valor === null ? "sin valor" : r.valor} · fuente {r.fuente}{r.nota ? ` · nota: ${r.nota}` : ""}</>}
        </div>
      )}
    </section>
  );
}

function TablaErrores({ filas }) {
  return (
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Errores por fila del archivo">
      <table className="comparison-table ficha-tabla" role="table">
        <caption className="sr-only">Errores por fila; la línea 1 es el encabezado</caption>
        <thead role="rowgroup">
          <tr role="row">{["Línea", "Columna", "Código", "Mensaje"].map((h) => <th key={h} scope="col" role="columnheader">{h}</th>)}</tr>
        </thead>
        <tbody role="rowgroup">
          {filas.map((e, i) => (
            <tr key={`${e.fila}-${e.codigo}-${i}`} role="row">
              <th scope="row" role="rowheader">{e.fila}</th>
              <td role="cell" data-label="Columna">{e.columna ?? "—"}</td>
              <td role="cell" data-label="Código">{e.codigo}</td>
              <td role="cell" data-label="Mensaje">{e.mensaje}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ImportacionCsv() {
  const [archivo, setArchivo] = useState(null);
  const [version, setVersion] = useState(0);
  const op = useOperacion();
  const enviando = op.fase === "enviando";
  function importar(e) {
    e.preventDefault();
    if (!archivo) return;
    op.ejecutar((cliente, signal) => importarCsv(cliente, RUTA_IMPORTACION, CAMPO_ARCHIVO, archivo, signal).then(validarResultadoImportacion));
  }
  useEffect(() => { if (op.fase === "ok") { setArchivo(null); setVersion((v) => v + 1); } }, [op.fase]);
  const error = op.fase === "error" ? op.error : null;
  return (
    <section className="prototype-card prototype-import" aria-labelledby="admin-csv-titulo">
      <p className="eyebrow"><span />Importación CSV · todo o nada</p>
      <h2 id="admin-csv-titulo">Importar observaciones desde CSV</h2>
      <p>
        UTF-8, coma como separador y encabezado exacto de ocho columnas, en este orden:
        <code> clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente</code>.
        El servidor valida el archivo completo: si una fila falla no se guarda ninguna, y reporta cada error con su línea (la 1 es el encabezado).
      </p>
      <Notice role="status">
        Reglas provisionales, <strong>pendientes de acuerdo del equipo (no aceptadas)</strong>: tamaño máximo, número de filas, BOM y tope de errores
        reportados los fija el servidor; como el CSV no tiene columna <code>nota</code>, hoy solo importa observaciones <code>DISPONIBLE</code>
        (las demás se registran una a una arriba).
      </Notice>
      <form onSubmit={importar} className="prototype-form" noValidate>
        <div className="prototype-field campo-admin">
          <label htmlFor="csv-archivo">Archivo CSV</label>
          <input id="csv-archivo" key={version} type="file" accept=".csv,text/csv" onChange={(e) => setArchivo(e.target.files?.[0] ?? null)} />
        </div>
        <div className="prototype-actions">
          <Button type="submit" loading={enviando} disabled={!archivo || enviando || !op.autenticada}>Validar e importar</Button>
        </div>
      </form>
      <div aria-live="polite" className="admin-estado">{enviando && "Validando e importando en el servidor…"}</div>
      <ErrorGeneral error={error && error.tipo !== "filas" ? error : null} />
      {error?.tipo === "filas" && (
        <div role="alert" className="error-box">
          <div>
            <strong>El archivo contiene errores: no se guardó ninguna fila</strong>
            <p>{error.mensaje}</p>
            <TablaErrores filas={error.filas} />
          </div>
        </div>
      )}
      {op.fase === "ok" && (
        <div role="status" className="admin-ok">
          <strong>Importación completa:</strong> el servidor guardó {op.resultado.insertadas} observaciones.
        </div>
      )}
    </section>
  );
}

// Se vuelve a montar al cambiar de sesión: formularios, resultados, errores y listas del usuario anterior desaparecen.
function PanelAdmin({ consulta }) {
  const catalogos = { localidades: useCatalogo("localidades"), indicadores: useCatalogo("indicadores"), fuentes: useCatalogo("fuentes") };
  // Tras un cambio en un catálogo, el resto de la aplicación (catálogo y mapa) vuelve a leer del servidor.
  const alCambiar = () => { Object.values(catalogos).forEach((c) => c.recargar()); consulta.reintentar?.(); };
  return (
    <>
      <div className="prototype-layout">
        <FormularioObservacion localidades={catalogos.localidades.items ?? []} indicadores={catalogos.indicadores.items ?? []} fuentes={catalogos.fuentes.items ?? []} />
        <ImportacionCsv />
      </div>
      <CatalogosAdmin catalogos={catalogos} alCambiar={alCambiar} />
    </>
  );
}

export function Administracion({ consulta }) {
  const { estado, usuario } = useAuth();
  const clave = claveDeSesion(estado, usuario);
  return (
    <main className="container page" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>05</span> ADMINISTRACIÓN <i /> ESCRITURA EN SERVIDOR</div>
      <header className="editorial-heading prototype-heading">
        <div>
          <p className="eyebrow">Solo con sesión · el servidor autoriza</p>
          <h1>Administrar.<br />Importar.</h1>
        </div>
        <p className="lead">Crea, corrige o elimina observaciones y carga un CSV completo. Cada acción se envía a la API con tu sesión; los permisos y las reglas de datos los valida el servidor.</p>
      </header>
      {estado !== "autenticada" ? (
        <Notice tone="warning" role="status">
          Inicia sesión para usar la administración. Sin sesión no se envía ninguna acción. <a className="access-secondary" href="#/acceso">Iniciar sesión</a>
        </Notice>
      ) : (
        <PanelAdmin key={clave} consulta={consulta} />
      )}
    </main>
  );
}
