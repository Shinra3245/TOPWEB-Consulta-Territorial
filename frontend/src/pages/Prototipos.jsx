import React from "react";
import { Notice } from "../components/UI";

// Campos y dominios tomados del contrato de API v1 (docs/contratos/openapi-v1.yaml).
// Maqueta: ningún control ejecuta acciones y ningún dato es real.
const INDICADORES = ["POBTOT", "VIVPAR_HAB", "VPH_C_ELEC"];
const ESTADOS = [
  { valor: "DISPONIBLE", texto: "Disponible (usa el valor)" },
  { valor: "SIN_DATO", texto: "Sin dato (valor vacío)" },
  { valor: "RESERVADO", texto: "Reservado (valor vacío)" },
  { valor: "NO_APLICA", texto: "No aplica (valor vacío)" },
];

function CampoPrototipo({ etiqueta, children }) {
  return (
    <label className="prototype-field">
      <span>{etiqueta}</span>
      {children}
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
        <CampoPrototipo etiqueta="Localidad (CVEGEO)">
          <input disabled inputMode="numeric" placeholder="Clave de nueve dígitos" />
        </CampoPrototipo>
        <CampoPrototipo etiqueta="Indicador">
          <select disabled defaultValue="">
            <option value="">Selecciona un indicador</option>
            {INDICADORES.map((indicador) => <option key={indicador} value={indicador}>{indicador}</option>)}
          </select>
        </CampoPrototipo>
        <CampoPrototipo etiqueta="Periodo (año de los datos)">
          <input disabled type="number" min="1900" max="2100" step="1" placeholder="Entre 1900 y 2100" />
        </CampoPrototipo>
        <CampoPrototipo etiqueta="Valor">
          <input disabled type="number" min="0" step="1" placeholder="Entero; vacío si el estado no es DISPONIBLE" />
        </CampoPrototipo>
        <CampoPrototipo etiqueta="Estado">
          <select disabled defaultValue="DISPONIBLE">
            {ESTADOS.map(({ valor, texto }) => <option key={valor} value={valor}>{texto}</option>)}
          </select>
        </CampoPrototipo>
        <CampoPrototipo etiqueta="Fuente">
          <input disabled placeholder="Código de fuente existente" />
        </CampoPrototipo>
        <CampoPrototipo etiqueta="Nota (opcional)">
          <textarea disabled rows={2} placeholder="Aclaración sobre el dato o su fuente" />
        </CampoPrototipo>
        <p className="report-footnote">
          Al validar, el servidor marcará cada error junto a su campo. Las
          observaciones tienen una sola fila por localidad, indicador y periodo.
        </p>
        <div className="prototype-actions">
          <button className="button button-primary" type="button" disabled>Guardar observación</button>
        </div>
      </form>
      <div className="prototype-import">
        <h3>Importar CSV</h3>
        <p>
          Encabezado de ocho columnas, en este orden: clave_localidad, nombre_localidad,
          indicador, periodo, unidad, valor, estado, fuente. Un error en cualquier fila
          rechaza el lote completo; la vista final mostrará los errores por fila y campo.
        </p>
        <CampoPrototipo etiqueta="Archivo CSV">
          <input type="file" accept=".csv,text/csv" disabled />
        </CampoPrototipo>
        <button className="button button-outline" type="button" disabled>Validar e importar</button>
      </div>
    </section>
  );
}

export function Prototipos() {
  return (
    <main className="container page" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>05</span> MESA DE TRABAJO <i /> MAQUETAS</div>
      <header className="editorial-heading prototype-heading">
        <div>
          <p className="eyebrow">Diseño en revisión</p>
          <h1>Administrar.<br />Documentar.</h1>
        </div>
        <p className="lead">Esta maqueta muestra la estructura prevista para administrar observaciones e importar CSV. No contiene registros ni realiza cambios. Las fichas PDF ya son funcionales desde el catálogo, el mapa y la comparación.</p>
      </header>
      <div className="prototype-layout">
        <AdministracionPrototipo />
      </div>
    </main>
  );
}
