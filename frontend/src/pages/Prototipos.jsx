import React from "react";
import { Notice } from "../components/UI";

const INDICADORES = ["POBTOT", "VIVPAR_HAB", "VPH_C_ELEC"];

function CampoPrototipo({ etiqueta, placeholder }) {
  return (
    <label className="prototype-field">
      <span>{etiqueta}</span>
      <input disabled placeholder={placeholder} />
    </label>
  );
}

function AdministracionPrototipo() {
  return (
    <section className="prototype-card" aria-labelledby="admin-prototype-title">
      <p className="eyebrow"><span />Vista prevista · solo prototipo</p>
      <h2 id="admin-prototype-title">Administración</h2>
      <Notice tone="warning" role="status">
        Acciones deshabilitadas. El rol y los permisos se deben validar en el servidor.
      </Notice>
      <form className="prototype-form">
        <CampoPrototipo etiqueta="CVEGEO" placeholder="Clave de nueve dígitos" />
        <CampoPrototipo etiqueta="Nombre de localidad" placeholder="Nombre según catálogo aceptado" />
        <label className="prototype-field">
          <span>Indicador</span>
          <select disabled defaultValue=""><option value="">Selecciona un indicador</option></select>
        </label>
        <CampoPrototipo etiqueta="Periodo" placeholder="Año de la observación" />
        <CampoPrototipo etiqueta="Valor y estado" placeholder="Validación según contrato" />
        <div className="prototype-actions">
          <button className="button button-primary" type="button" disabled>Guardar observación</button>
        </div>
      </form>
      <div className="prototype-import">
        <h3>Importar CSV</h3>
        <p>La vista final mostrará errores por fila y campo que devuelva la API.</p>
        <label className="prototype-field"><span>Archivo CSV</span><input type="file" accept=".csv,text/csv" disabled /></label>
        <button className="button button-outline" type="button" disabled>Validar e importar</button>
      </div>
    </section>
  );
}

function FichaPrototipo({ titulo }) {
  return (
    <article className="prototype-report" aria-label={titulo}>
      <header>
        <p className="eyebrow">Consulta Territorial · Celaya</p>
        <h3>{titulo}</h3>
        <p>ITER 2020 · localidad pendiente de selección</p>
      </header>
      <Notice tone="warning" role="status">
        Vista de estructura. No se genera ni descarga un archivo PDF.
      </Notice>
      <dl className="report-meta">
        <dt>Localidad / CVEGEO</dt><dd>Esperando selección del catálogo</dd>
        <dt>Fecha de emisión</dt><dd>No generado</dd>
      </dl>
      <div className="table-scroll" tabIndex={0} role="region" aria-label={`Indicadores de ${titulo}`}>
        <table className="comparison-table">
          <thead><tr><th scope="col">Indicador</th><th scope="col">Conteo</th><th scope="col">Periodo y fuente</th></tr></thead>
          <tbody>{INDICADORES.map((indicador) => (
            <tr key={indicador}>
              <th scope="row">{indicador}</th>
              <td>Esperando observación de API</td>
              <td>Esperando metadatos de API</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      <p className="report-footnote">Los conteos describen información censal; esta ficha no emite riesgos, aptitud ni un ganador.</p>
    </article>
  );
}

export function Prototipos() {
  return (
    <main className="container page" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>05</span> MESA DE TRABAJO <i /> MAQUETAS</div>
      <header className="editorial-heading prototype-heading">
        <div>
          <p className="eyebrow">Diseño en revisión <span>/</span> T03</p>
          <h1>Administrar.<br />Documentar.</h1>
        </div>
        <p className="lead">Estas maquetas muestran la estructura prevista para gestionar observaciones y presentar fichas. No contienen registros ni realizan cambios o descargas.</p>
      </header>
      <div className="prototype-layout">
        <AdministracionPrototipo />
        <section className="prototype-card" aria-labelledby="reports-prototype-title">
          <p className="eyebrow"><span />Vista prevista · solo prototipo</p>
          <h2 id="reports-prototype-title">Fichas</h2>
          <FichaPrototipo titulo="Ficha individual" />
          <FichaPrototipo titulo="Ficha comparativa A/B" />
        </section>
      </div>
    </main>
  );
}
