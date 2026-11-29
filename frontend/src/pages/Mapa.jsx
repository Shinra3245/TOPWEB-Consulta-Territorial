import React from "react";
import { AvisoCatalogo, DetalleLocalidad, ListaLocalidades } from "./Catalogo";
import { TerritoryMap } from "../map/TerritoryMap";

export function Mapa({ consulta, seleccionada, onSelect }) {
  const items = consulta.localidades?.items ?? [];
  return (
    <main className="container page" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>03</span> CARTOGRAFÍA DE REFERENCIA <i /> PUNTOS PUBLICADOS</div>
      <h1>Mapa de localidades</h1>
      <AvisoCatalogo consulta={consulta} />
      <div className="map-layout">
        <div className="map-frame"><TerritoryMap localidades={items} seleccionada={seleccionada} onSelect={onSelect} /></div>
        {items.length > 0 && (
          <aside className="map-side">
            <DetalleLocalidad localidad={seleccionada} />
            <ListaLocalidades items={items} seleccionada={seleccionada} onSelect={onSelect} />
          </aside>
        )}
      </div>
    </main>
  );
}
