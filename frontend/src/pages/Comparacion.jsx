import React from "react";
import { AvisoCatalogo } from "./Catalogo";
import { Notice } from "../components/UI";
import { resolverComparacion } from "../utils/seleccion.mjs";

const INDICADORES = ["POBTOT", "VIVPAR_HAB", "VPH_C_ELEC"];

function SelectorLocalidad({ lado, localidades, valor, otraClave, onChange, disabled }) {
  const etiqueta = lado === "a" ? "Localidad A" : "Localidad B";
  return (
    <label className="comparison-select">
      <span className="comparison-select-label"><b>{lado.toUpperCase()}</b>{etiqueta}</span>
      <select disabled={disabled} value={valor ?? ""} onChange={(event) => onChange(lado, event.target.value)}>
        <option value="">{disabled ? "Catálogo pendiente" : "Selecciona una localidad"}</option>
        {localidades
          .filter((localidad) => /^\d{9}$/.test(localidad.clave_oficial))
          .map((localidad) => (
            <option
              key={localidad.clave_oficial}
              value={localidad.clave_oficial}
              disabled={localidad.clave_oficial === otraClave && localidad.clave_oficial !== valor}
            >
              {localidad.nombre} · {localidad.clave_oficial}{localidad.clave_oficial === otraClave && localidad.clave_oficial !== valor ? " · ya elegida" : ""}
            </option>
          ))}
      </select>
    </label>
  );
}

export function Comparacion({ consulta, search, onSelect }) {
  const localidades = consulta.localidades?.items ?? [];
  const seleccion = resolverComparacion(search, localidades);

  return (
    <main className="container page comparison-page" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>04</span> CONSULTA COMPARATIVA <i /> ITER 2020</div>
      <header className="editorial-heading">
        <div>
          <p className="eyebrow">Dos localidades <span>/</span> un mismo periodo</p>
          <h1>Comparar con contexto.</h1>
        </div>
        <p className="lead">Selecciona dos localidades distintas. La selección queda en la dirección para poder volver a ella.</p>
      </header>
      <AvisoCatalogo consulta={consulta} />
      <div className="comparison-selectors">
        <SelectorLocalidad lado="a" localidades={localidades} valor={seleccion.a?.clave_oficial} otraClave={seleccion.b?.clave_oficial} onChange={onSelect} disabled={!localidades.length} />
        <SelectorLocalidad lado="b" localidades={localidades} valor={seleccion.b?.clave_oficial} otraClave={seleccion.a?.clave_oficial} onChange={onSelect} disabled={!localidades.length} />
      </div>

      {seleccion.a && seleccion.b && !seleccion.comparable && (
        <Notice tone="warning" role="status">Selecciona dos CVEGEO distintos para comparar.</Notice>
      )}
      <section className="comparison-preview" aria-labelledby="comparison-title">
        <div className="comparison-sheet-heading">
          <div>
            <p className="eyebrow">Hoja de comparación <span>/</span> 2020</p>
            <h2 id="comparison-title">{seleccion.comparable ? `${seleccion.a.nombre} / ${seleccion.b.nombre}` : "Indicadores seleccionados"}</h2>
          </div>
          <span className="sheet-number">ITER<br /><b>20</b></span>
        </div>
        {!seleccion.comparable && (
          <p className="comparison-empty">
            <span>Elige dos localidades para preparar la consulta. Los conteos, fuentes y estados aparecerán cuando la API publique observaciones.</span>
            <strong>Falta seleccionar A y B</strong>
          </p>
        )}
        {seleccion.comparable && (
          <Notice tone="warning" role="status">
            La API todavía no configura observaciones. No se muestran valores ni fuentes de ejemplo.
          </Notice>
        )}
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Tabla de observaciones comparativas">
            <table className="comparison-table">
              <thead>
                <tr>
                  <th scope="col">Indicador</th>
                  <th scope="col">{seleccion.a?.nombre ?? "Localidad A"}</th>
                  <th scope="col">{seleccion.b?.nombre ?? "Localidad B"}</th>
                </tr>
              </thead>
              <tbody>
                {INDICADORES.map((indicador) => (
                  <tr key={indicador}>
                    <th scope="row">{indicador}</th>
                    <td>{seleccion.comparable ? "Observación pendiente de API" : "Por seleccionar"}</td>
                    <td>{seleccion.comparable ? "Observación pendiente de API" : "Por seleccionar"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
        </div>
        <p className="comparison-footnote">No se calculan porcentajes entre universos ni se asigna un ganador.</p>
      </section>
    </main>
  );
}
