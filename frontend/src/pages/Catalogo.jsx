import React, { useMemo, useState } from "react";
import { Search } from "lucide-react";
import { ErrorNotice, Notice } from "../components/UI";
import { GeoPulse } from "../components/GeoPulse";
import { filtrarLocalidades, formatearCoordenada, tieneCoordenadas } from "../utils/localidades.mjs";
import { FichaLocalidad } from "../components/Ficha";
import { urlDeComparacion } from "../utils/seleccion.mjs";

export function AvisoCatalogo({ consulta }) {
  const c = consulta.localidades;
  if (!c) return <GeoPulse title="Cargando catálogo…" delay={300} />;
  if (c.estado === "ok") return null;
  if (c.estado === "not_configured")
    return <Notice tone="warning" role="status">El catálogo de localidades aún no está configurado en la API. No se muestran localidades de ejemplo.</Notice>;
  if (c.estado === "auth_required")
    return <Notice tone="warning" role="status">La API exige una sesión. <a className="access-secondary" href="#/acceso">Iniciar sesión</a></Notice>;
  if (c.estado === "forbidden")
    return <Notice tone="warning" role="status">La cuenta actual no tiene permiso para consultar este recurso. Solicita acceso al equipo.</Notice>;
  if (c.estado === "empty")
    return <Notice tone="warning" role="status">La API respondió sin localidades.</Notice>;
  return <ErrorNotice titulo="No se pudo cargar el catálogo" error={c.mensaje} reintentar={consulta.reintentar} />;
}

export function Catalogo({ consulta, seleccionada, onSelect }) {
  const [q, setQ] = useState("");
  const items = consulta.localidades?.items ?? [];
  const visibles = useMemo(() => filtrarLocalidades(items, q), [items, q]);
  return (
    <main className="container page" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>02</span> ÍNDICE DE LOCALIDADES <i /> CELAYA, GUANAJUATO</div>
      <h1>Catálogo de localidades</h1>
      <AvisoCatalogo consulta={consulta} />
      {items.length > 0 && (
        <>
          <label className="search-field">
            <Search size={18} aria-hidden="true" />
            <span className="sr-only">Buscar localidad</span>
            <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar por nombre, municipio o clave" />
          </label>
          <ListaLocalidades items={visibles} seleccionada={seleccionada} onSelect={onSelect} />
          {visibles.length === 0 && <p>Sin coincidencias.</p>}
          {seleccionada && <DetalleLocalidad localidad={seleccionada} />}
        </>
      )}
    </main>
  );
}

export function ListaLocalidades({ items, seleccionada, onSelect }) {
  return (
    <ul className="locality-list">
      {items.map((l) => (
        <li key={l.id}>
          <button type="button" aria-pressed={seleccionada?.id === l.id} onClick={() => onSelect?.(l)}>
            <strong>{l.nombre}</strong>
            <span>{l.municipio || "Municipio sin dato"} · clave {l.clave_oficial || "sin dato"}</span>
          </button>
        </li>
      ))}
    </ul>
  );
}

export function DetalleLocalidad({ localidad }) {
  if (!localidad) return <p className="muted">Selecciona una localidad para ver su ficha.</p>;
  return (
    <section aria-label="Ficha de localidad">
      <h2>{localidad.nombre}</h2>
      <dl className="facts">
        <dt>Municipio</dt><dd>{localidad.municipio || "Sin dato"}</dd>
        <dt>Clave oficial</dt><dd>{localidad.clave_oficial || "Sin dato"}</dd>
        <dt>Latitud</dt><dd>{formatearCoordenada(localidad.latitud)}</dd>
        <dt>Longitud</dt><dd>{formatearCoordenada(localidad.longitud)}</dd>
      </dl>
      {!tieneCoordenadas(localidad) && <Notice>Esta localidad no tiene coordenadas; aparece en el listado pero no en el mapa.</Notice>}
      <FichaLocalidad cvegeo={localidad.clave_oficial} />
      <p className="detail-actions">
        <a className="button button-outline" href={urlDeComparacion(localidad, null)}>
          Usar como localidad A en comparación
        </a>
      </p>
    </section>
  );
}
