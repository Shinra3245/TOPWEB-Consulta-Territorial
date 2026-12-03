import React, { useEffect, useRef, useState } from "react";
import { Button, Notice } from "../components/UI";
import { useOperacion } from "../hooks/useOperacion";
import {
  ENTIDADES, TIPOS, construirAltaCatalogo, construirCambioCatalogo, formularioDeItem, formularioVacio, rutaCatalogo, validarItem,
} from "../utils/adminCatalogos.mjs";
import { enlaceSeguro } from "../utils/ficha.mjs";

function ErrorGeneral({ error, campos }) {
  const ref = useRef(null);
  useEffect(() => { ref.current?.focus(); }, [error]);
  if (!error) return null;
  const otros = Object.entries(error.campos ?? {}).filter(([c]) => !campos.includes(c));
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

// Un enlace solo es hipervínculo si es http/https; cualquier otro texto se muestra tal cual y sin href.
function Enlace({ valor }) {
  if (!valor) return "—";
  const href = enlaceSeguro(valor);
  return href
    ? <a href={href} target="_blank" rel="noopener noreferrer">{href}</a>
    : <span title="No es un enlace http/https; se muestra como texto">{valor} (no es un enlace válido)</span>;
}

function celda(tipo, item, campo) {
  const v = item[campo];
  if (campo === "enlace") return <Enlace valor={v} />;
  if (v === null || v === undefined || v === "") return campo === "latitud" || campo === "longitud" ? "Sin coordenadas" : "—";
  return String(v);
}

function Catalogo({ tipo, catalogo, alCambiar }) {
  const def = ENTIDADES[tipo];
  const [f, setF] = useState(formularioVacio(tipo));
  const [editando, setEditando] = useState(null); // elemento tal como lo devolvió el servidor
  const [locales, setLocales] = useState({});
  const [confirmando, setConfirmando] = useState(null);
  const [accion, setAccion] = useState(null);
  const op = useOperacion();
  const enviando = op.fase === "enviando";
  const nombres = def.campos.map((c) => c.campo);
  const errorDe = (c) => locales[c] ?? op.error?.campos?.[c];
  const set = (campo) => (e) => { setF((x) => ({ ...x, [campo]: e.target.value })); setLocales((x) => ({ ...x, [campo]: undefined })); };

  // Tras un cambio correcto: se vuelve a pedir la lista al servidor y se limpia el formulario.
  const procesado = useRef(null);
  useEffect(() => {
    if (op.fase !== "ok" || procesado.current === op.resultado) return;
    procesado.current = op.resultado;
    setF(formularioVacio(tipo)); setEditando(null); setLocales({}); setConfirmando(null);
    alCambiar();
  }, [op.fase, op.resultado]); // eslint-disable-line react-hooks/exhaustive-deps

  function enviar(e) {
    e.preventDefault();
    setConfirmando(null);
    setAccion(editando ? "editar" : "crear");
    if (editando) {
      const r = construirCambioCatalogo(tipo, f, editando);
      if (r.errores) { setLocales(r.errores); return; }
      setLocales({});
      op.ejecutar((c, signal) => c(rutaCatalogo(tipo, editando[def.clave]), { method: "PATCH", body: r.cuerpo, signal }).then((x) => ({ guardado: validarItem(tipo, x) })));
    } else {
      setLocales({});
      const { cuerpo } = construirAltaCatalogo(tipo, f);
      op.ejecutar((c, signal) => c(def.ruta, { method: "POST", body: cuerpo, signal }).then((x) => ({ guardado: validarItem(tipo, x) })));
    }
  }
  function eliminar(item) {
    setAccion("eliminar");
    setConfirmando(null);
    op.ejecutar((c, signal) => c(rutaCatalogo(tipo, item[def.clave]), { method: "DELETE", signal }).then(() => ({ eliminado: item[def.clave] })));
  }
  function editar(item) {
    setEditando(item); setF(formularioDeItem(tipo, item)); setLocales({}); setConfirmando(null);
    setTimeout(() => document.getElementById(`cat-${tipo}-${nombres.find((n) => n !== def.clave)}`)?.focus(), 0);
  }
  function cancelarEdicion() { setEditando(null); setF(formularioVacio(tipo)); setLocales({}); }

  const r = op.fase === "ok" ? op.resultado : null;
  const items = catalogo.items;
  return (
    <div>
      <form className="prototype-form" onSubmit={enviar} noValidate aria-labelledby={`cat-${tipo}-encabezado`}>
        <h3 id={`cat-${tipo}-encabezado`} style={{ gridColumn: "1 / -1" }}>
          {editando ? `Editar ${def.singular}: ${def.nombre(editando)}` : `Nueva ${def.singular}`}
        </h3>
        {def.campos.map((c) => {
          const id = `cat-${tipo}-${c.campo}`;
          const err = errorDe(c.campo);
          const bloqueado = Boolean(editando && c.clave);
          const comunes = { id, value: f[c.campo], onChange: set(c.campo), "aria-invalid": err ? true : undefined, "aria-describedby": [err && `${id}-error`, c.ayuda && `${id}-ayuda`].filter(Boolean).join(" ") || undefined, readOnly: bloqueado || undefined };
          return (
            <div className="prototype-field campo-admin" key={c.campo}>
              <label htmlFor={id}>{c.etiqueta}{c.opcional ? " (opcional)" : ""}{bloqueado ? " — no se puede cambiar" : ""}</label>
              {c.largo ? <textarea {...comunes} rows={3} />
                : <input {...comunes} type={c.fecha ? "date" : "text"} inputMode={c.numerico ? "decimal" : undefined} autoComplete="off" />}
              {c.ayuda && <span id={`${id}-ayuda`} className="admin-ayuda">{c.ayuda}</span>}
              {err && <span id={`${id}-error`} className="campo-error">{err}</span>}
            </div>
          );
        })}
        {locales._general && <p className="campo-error" role="alert" style={{ gridColumn: "1 / -1" }}>{locales._general}</p>}
        <div className="prototype-actions admin-acciones">
          <Button type="submit" loading={enviando && accion !== "eliminar"} disabled={enviando}>{editando ? "Guardar cambios" : `Crear ${def.singular}`}</Button>
          {editando && <Button type="button" variant="outline" onClick={cancelarEdicion} disabled={enviando}>Cancelar edición</Button>}
        </div>
      </form>
      <div aria-live="polite" className="admin-estado">{enviando && "Enviando al servidor…"}</div>
      <ErrorGeneral error={op.fase === "error" ? op.error : null} campos={nombres} />
      {r && (
        <div role="status" className="admin-ok">
          {r.eliminado ? <strong>{def.singular[0].toUpperCase() + def.singular.slice(1)} eliminada en el servidor: {r.eliminado}.</strong>
            : <strong>Guardado en el servidor: {def.nombre(r.guardado)}.</strong>}
        </div>
      )}

      <h3>Registrados en el servidor</h3>
      <div aria-live="polite" className="admin-estado">{catalogo.cargando && "Actualizando la lista…"}</div>
      {catalogo.error && (
        <div className="error-box" role="alert"><div>
          <strong>No se pudo leer la lista de {def.plural}</strong><p>{catalogo.error.mensaje}</p>
          <Button type="button" variant="outline" onClick={catalogo.recargar}>Reintentar</Button>
        </div></div>
      )}
      {items && items.length === 0 && <p>No hay {def.plural} registradas en el servidor.</p>}
      {items && items.length > 0 && (
        <div className="table-scroll" tabIndex={0} role="region" aria-label={`Lista de ${def.plural}`}>
          <table className="comparison-table ficha-tabla" role="table">
            <caption className="sr-only">{def.plural} registradas</caption>
            <thead role="rowgroup">
              <tr role="row">
                {def.campos.map((c) => <th key={c.campo} scope="col" role="columnheader">{c.etiqueta.replace(/ \(.*\)/, "")}</th>)}
                <th scope="col" role="columnheader">Acciones</th>
              </tr>
            </thead>
            <tbody role="rowgroup">
              {items.map((it) => {
                const k = it[def.clave];
                return (
                  <tr key={k} role="row">
                    {def.campos.map((c, n) => n === 0
                      ? <th key={c.campo} scope="row" role="rowheader">{celda(tipo, it, c.campo)}</th>
                      : <td key={c.campo} role="cell" data-label={c.etiqueta.replace(/ \(.*\)/, "")}>{celda(tipo, it, c.campo)}</td>)}
                    <td role="cell" data-label="Acciones">
                      {confirmando === k ? (
                        <span className="admin-confirmar" role="group" aria-label={`Confirmar eliminación de ${k}`}>
                          <Button type="button" onClick={() => eliminar(it)} disabled={enviando}>Confirmar eliminación</Button>
                          <Button type="button" variant="outline" onClick={() => setConfirmando(null)}>Cancelar</Button>
                        </span>
                      ) : (
                        <span className="admin-confirmar">
                          <Button type="button" variant="outline" onClick={() => editar(it)} disabled={enviando} aria-label={`Editar ${k}`}>Editar</Button>
                          <Button type="button" variant="outline" onClick={() => setConfirmando(k)} disabled={enviando} aria-label={`Eliminar ${k}`}>Eliminar…</Button>
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function CatalogosAdmin({ catalogos, alCambiar }) {
  const [tipo, setTipo] = useState("localidades");
  return (
    <section className="prototype-card admin-catalogos" aria-labelledby="admin-cat-titulo">
      <p className="eyebrow"><span />Catálogos · escritura en el servidor</p>
      <h2 id="admin-cat-titulo">Localidades, indicadores y fuentes</h2>
      <Notice role="status">
        Las listas se leen del servidor. Eliminar pide confirmación y el servidor lo rechaza (409) si hay observaciones que dependen del registro.
        Esta pantalla no determina tu rol: el servidor responde 401/403 y no se guarda nada.
      </Notice>
      <div className="admin-pestanas" role="group" aria-label="Catálogo a administrar">
        {TIPOS.map((t) => (
          <Button key={t} type="button" variant={t === tipo ? "primary" : "outline"} aria-pressed={t === tipo} onClick={() => setTipo(t)}>
            {ENTIDADES[t].plural[0].toUpperCase() + ENTIDADES[t].plural.slice(1)}
          </Button>
        ))}
      </div>
      <Catalogo key={tipo} tipo={tipo} catalogo={catalogos[tipo]} alCambiar={alCambiar} />
    </section>
  );
}
