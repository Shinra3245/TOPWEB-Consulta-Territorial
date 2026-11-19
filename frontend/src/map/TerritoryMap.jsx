import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { Layers } from "lucide-react";
import { GeoPulse } from "../components/GeoPulse";
import { tieneCoordenadas } from "../utils/localidades.mjs";

// Derivado de ATLAS frontend/src/map/TerritoryMap.jsx @9047da8. Retirados:
// zonas/envolventes municipales (convexHull/expandRing), minimapa, pines A/B
// y comparación. Solo puntos con coordenadas reales; atribución OSM.
const CELAYA = [20.5235, -100.8157];

const reducirMovimiento = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export function TerritoryMap({ localidades = [], seleccionada = null, onSelect }) {
  const container = useRef(null);
  const mapRef = useRef(null);
  const pointsRef = useRef(null);
  const selectionRef = useRef(null);
  const tileRef = useRef(null);
  const handlerRef = useRef(onSelect);
  const baseReadyRef = useRef(false);
  const stopLoadingRef = useRef(null);
  const [offline, setOffline] = useState(false);
  const [tilesEnabled, setTilesEnabled] = useState(true);
  const [mapLoading, setMapLoading] = useState(true);
  handlerRef.current = onSelect;

  useEffect(() => {
    baseReadyRef.current = false;
    let active = true;
    let loadingTimer;
    const map = L.map(container.current, { attributionControl: true }).setView(CELAYA, 11);
    mapRef.current = map;
    L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);
    const tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors',
      maxZoom: 18,
    });
    let failures = 0;
    function stopLoading() {
      window.clearTimeout(loadingTimer);
      loadingTimer = null;
      if (active) setMapLoading(false);
    }
    function unavailable() {
      if (!active) return;
      stopLoading();
      setOffline(true);
      setTilesEnabled(false);
      if (map.hasLayer(tiles)) map.removeLayer(tiles);
      baseReadyRef.current = false;
    }
    stopLoadingRef.current = stopLoading;
    tiles.on("loading", () => {
      failures = 0;
      if (!active || baseReadyRef.current) return;
      setMapLoading(true);
      setOffline(false);
      if (!loadingTimer) loadingTimer = window.setTimeout(unavailable, 12000);
    });
    tiles.on("load", () => {
      if (!active || !map.hasLayer(tiles)) return;
      stopLoading();
      baseReadyRef.current = true;
    });
    tiles.on("tileerror", () => {
      if (!active || !map.hasLayer(tiles)) return;
      failures++;
      if (failures >= 3) unavailable();
    });
    tiles.on("tileload", () => {
      if (active && map.hasLayer(tiles)) setOffline(false);
    });
    tiles.addTo(map);
    tileRef.current = tiles;
    pointsRef.current = L.layerGroup().addTo(map);
    selectionRef.current = L.layerGroup().addTo(map);
    const observer = new ResizeObserver(() => map.invalidateSize({ animate: false }));
    observer.observe(container.current);
    return () => {
      active = false;
      window.clearTimeout(loadingTimer);
      stopLoadingRef.current = null;
      tiles.off();
      observer.disconnect();
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const points = pointsRef.current;
    if (!map || !points) return;
    points.clearLayers();
    const reduce = reducirMovimiento();
    const conCoords = localidades.filter(tieneCoordenadas);
    conCoords.forEach((loc, index) => {
      const marker = L.circleMarker([loc.latitud, loc.longitud], {
        radius: 5,
        color: "#098c9e",
        weight: 1,
        fillColor: "#5bcad5",
        fillOpacity: 0.8,
        className: reduce ? "" : "locality-point",
      });
      const text = document.createElement("span");
      text.textContent = `${loc.nombre} · ${loc.municipio}`;
      marker.bindTooltip(text, { direction: "top" });
      marker.on("click", () => handlerRef.current?.(loc));
      marker.addTo(points);
      const path = marker.getElement?.() || marker._path;
      if (path && !reduce) path.style.animationDelay = `${Math.min(index, 28) * 16}ms`;
    });
    if (conCoords.length > 1)
      map.fitBounds(conCoords.map((l) => [l.latitud, l.longitud]), { padding: [40, 40], maxZoom: 13, animate: false });
    else if (conCoords.length === 1)
      map.setView([conCoords[0].latitud, conCoords[0].longitud], 13, { animate: false });
  }, [localidades]);

  useEffect(() => {
    const group = selectionRef.current;
    const map = mapRef.current;
    if (!group || !map) return;
    group.clearLayers();
    // Una localidad sin coordenadas se lista, pero no se dibuja ni se centra.
    if (!tieneCoordenadas(seleccionada)) return;
    const marker = L.marker([seleccionada.latitud, seleccionada.longitud], {
      zIndexOffset: 1000,
      icon: L.divIcon({
        className: "selected-map-marker",
        html: '<span class="map-pin pin-a"></span>',
        iconSize: [36, 44],
        iconAnchor: [18, 43],
      }),
    }).addTo(group);
    const tooltip = document.createElement("strong");
    tooltip.textContent = seleccionada.nombre;
    marker.bindTooltip(tooltip, { permanent: true, direction: "bottom", offset: [0, 3], className: "selection-tooltip" });
    map.setView([seleccionada.latitud, seleccionada.longitud], Math.max(map.getZoom(), 13), { animate: false });
  }, [seleccionada]);

  function toggleTiles() {
    const map = mapRef.current;
    const tiles = tileRef.current;
    if (!map || !tiles) return;
    baseReadyRef.current = false;
    if (map.hasLayer(tiles)) {
      map.removeLayer(tiles);
      setTilesEnabled(false);
      stopLoadingRef.current?.();
    } else {
      setMapLoading(true);
      setOffline(false);
      tiles.addTo(map);
      setTilesEnabled(true);
    }
  }

  return (
    <div className="territory-map">
      <div ref={container} className="leaflet-host" role="region" aria-label="Mapa de referencia de localidades de Celaya" aria-busy={mapLoading && tilesEnabled && !offline} />
      {mapLoading && tilesEnabled && !offline && (
        <GeoPulse variant="map" title="Cargando mapa de referencia…" detail="Cartografía base · OpenStreetMap" delay={450} />
      )}
      <div className="map-top-label"><span className="map-status-dot" />LOCALIDADES · CELAYA</div>
      <div className="map-tools">
        <button className="icon-button" aria-label={tilesEnabled ? "Ocultar mapa base" : "Mostrar mapa base"} title="Alternar mapa base" aria-pressed={tilesEnabled} onClick={toggleTiles}>
          <Layers size={19} />
        </button>
      </div>
      {(offline || !tilesEnabled) && (
        <div className="map-note">
          {offline ? "Sin mapa base. El listado sigue disponible." : "Mapa base oculto. El listado sigue disponible."}
        </div>
      )}
    </div>
  );
}
