/* Cliente de consulta territorial (catálogo, mapa Leaflet, detalle y comparación A/B).
   - Reutiliza el proveedor único de ./firebase-sesion.js (sin duplicar Firebase Auth).
   - Envía Authorization: Bearer <ID token> a /api/v1/* (sin token en URL, logs ni localStorage).
   - A prueba de carreras: AbortController + secuencias monotónicas por canal (sesión, catálogo, detalle, comparación).
   - Limpia todos los datos, marcadores de mapa y DOM al salir o cambiar de cuenta. */

import {
  syncHeaderSession,
  apiFetchJson,
  apiFetchPdf,
  initFirebaseSession,
  parseFirebaseConfig,
} from "./firebase-sesion.js";

const CELAYA_CENTER = [20.5235, -100.8157];
const CVEGEO_RE = /^[0-9]{9}$/;

const root = document.getElementById("main-content");
if (root) {
  const apiBase = (root.dataset.apiBase || "/api/v1").replace(/\/$/, "");
  const perfilUrl = root.dataset.perfilUrl || `${apiBase}/perfil`;
  const firebaseConfig = parseFirebaseConfig(root.dataset.firebaseConfig || "");

  const mapEl = document.getElementById("mapa-consulta");
  const mapBadgeText = root.querySelector("[data-map-badge-text]");
  const mapOverlay = root.querySelector("[data-map-overlay]");
  const mapOverlayText = root.querySelector("[data-map-overlay-text]");
  const mapCountEl = root.querySelector("[data-map-count]");
  const tileErrorEl = root.querySelector("[data-tile-error]");

  const sessionBar = root.querySelector("[data-consulta-session]");
  const sessionNombre = root.querySelector("[data-session-nombre]");
  const sessionRol = root.querySelector("[data-session-rol]");
  const signoutBtn = root.querySelector("[data-consulta-signout]");
  const signoutForbiddenBtn = root.querySelector("[data-consulta-signout-forbidden]");

  const authRequiredBox = root.querySelector("[data-auth-required]");
  const authForbiddenBox = root.querySelector("[data-auth-forbidden]");
  const statusEl = root.querySelector("[data-consulta-status]");
  const errorEl = root.querySelector("[data-consulta-error]");
  const retryWrap = root.querySelector("[data-consulta-retry-wrap]");
  const retryBtn = root.querySelector("[data-consulta-retry]");

  const searchInput = document.getElementById("filtro-localidad");
  const periodoInput = document.getElementById("filtro-periodo");
  const catalogSummary = root.querySelector("[data-catalog-summary]");
  const catalogList = root.querySelector("[data-localidades-list]");

  const detallePeriodoBadge = root.querySelector("[data-detalle-periodo]");
  const detalleMeta = root.querySelector("[data-detalle-meta]");
  const detalleNombre = root.querySelector("[data-detalle-nombre]");
  const detalleCvegeo = root.querySelector("[data-detalle-cvegeo]");
  const detalleCoords = root.querySelector("[data-detalle-coords]");
  const detalleTbody = root.querySelector("[data-detalle-tbody]");
  const detalleFuentes = root.querySelector("[data-detalle-fuentes]");

  const selectorA = document.getElementById("selector-a");
  const selectorB = document.getElementById("selector-b");
  const compareBtn = root.querySelector("[data-btn-comparar]");
  const pdfLocalidadBtn = root.querySelector("[data-btn-pdf-localidad]");
  const pdfComparacionBtn = root.querySelector("[data-btn-pdf-comparacion]");
  const compWrap = root.querySelector("[data-comparacion-wrap]");
  const compHeadA = root.querySelector("[data-comp-head-a]");
  const compHeadB = root.querySelector("[data-comp-head-b]");
  const compTbody = root.querySelector("[data-comparacion-tbody]");
  const compFuentes = root.querySelector("[data-comparacion-fuentes]");

  let authInstance = null;
  let authMod = null;
  let currentUser = null;
  let currentUid = null;

  let allLocalidades = [];
  let selectedA = null;
  let selectedB = null;

  let sessionSeq = 0;
  let catalogSeq = 0;
  let detailSeq = 0;
  let compareSeq = 0;
  let pdfSeq = 0;

  let sessionCtrl = null;
  let catalogCtrl = null;
  let detailCtrl = null;
  let compareCtrl = null;
  let pdfCtrl = null;
  let pdfBusy = false;
  let searchTimer = null;

  let leafletMap = null;
  let markersLayer = null;
  const markerByCvegeo = new Map();
  const MENSAJE_PERIODO_INVALIDO = "El periodo debe ser un año entero entre 1900 y 2100.";

  function setStatus(msg) {
    if (!statusEl) return;
    statusEl.textContent = msg || "";
    statusEl.hidden = !msg;
  }

  function setError(msg, allowRetry = false) {
    if (errorEl) {
      errorEl.textContent = msg || "";
      errorEl.hidden = !msg;
    }
    if (retryWrap) {
      retryWrap.hidden = !allowRetry;
    }
  }

  function syncPdfButtons() {
    const periodoValido = readPeriodo() !== null;
    const canLocalidad = Boolean(currentUser && !pdfBusy && periodoValido && CVEGEO_RE.test(selectedA || ""));
    if (pdfLocalidadBtn) {
      pdfLocalidadBtn.disabled = !canLocalidad;
      if (canLocalidad) pdfLocalidadBtn.removeAttribute("aria-disabled");
      else pdfLocalidadBtn.setAttribute("aria-disabled", "true");
      pdfLocalidadBtn.setAttribute("aria-busy", pdfBusy ? "true" : "false");
    }

    const a = selectorA?.value || "";
    const b = selectorB?.value || "";
    const canComparacion = Boolean(currentUser && !pdfBusy && periodoValido && CVEGEO_RE.test(a) && CVEGEO_RE.test(b) && a !== b);
    if (pdfComparacionBtn) {
      pdfComparacionBtn.disabled = !canComparacion;
      if (canComparacion) pdfComparacionBtn.removeAttribute("aria-disabled");
      else pdfComparacionBtn.setAttribute("aria-disabled", "true");
      pdfComparacionBtn.setAttribute("aria-busy", pdfBusy ? "true" : "false");
    }
  }

  function cancelPdfDownload() {
    if (pdfCtrl) {
      pdfCtrl.abort();
      pdfCtrl = null;
    }
    pdfSeq += 1;
    pdfBusy = false;
    syncPdfButtons();
  }

  function setControlsEnabled(enabled) {
    for (const el of [searchInput, periodoInput, selectorA, selectorB, compareBtn]) {
      if (!el) continue;
      el.disabled = !enabled;
      if (enabled) {
        el.removeAttribute("aria-disabled");
      } else {
        el.setAttribute("aria-disabled", "true");
      }
    }
    if (compareBtn) compareBtn.disabled = !enabled || readPeriodo() === null;
    syncPdfButtons();
  }

  function abortAllRequests() {
    if (searchTimer) {
      clearTimeout(searchTimer);
      searchTimer = null;
    }
    for (const ctrl of [sessionCtrl, catalogCtrl, detailCtrl, compareCtrl, pdfCtrl]) {
      if (ctrl) ctrl.abort();
    }
    sessionCtrl = null;
    catalogCtrl = null;
    detailCtrl = null;
    compareCtrl = null;
    pdfCtrl = null;
    pdfBusy = false;
    sessionSeq += 1;
    catalogSeq += 1;
    detailSeq += 1;
    compareSeq += 1;
    pdfSeq += 1;
  }

  function ensureMap() {
    if (leafletMap || !mapEl || typeof window.L === "undefined") return;
    leafletMap = window.L.map(mapEl, { zoomControl: true }).setView(CELAYA_CENTER, 11);
    const tiles = window.L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: "&copy; OpenStreetMap contributors",
    });
    tiles.on("tileerror", () => {
      if (tileErrorEl) tileErrorEl.hidden = false;
    });
    tiles.addTo(leafletMap);
    markersLayer = window.L.layerGroup().addTo(leafletMap);
  }

  function clearMapMarkers() {
    markerByCvegeo.clear();
    if (markersLayer) markersLayer.clearLayers();
  }

  function renderMapMarkers(localidades, focusCvegeo = "") {
    ensureMap();
    clearMapMarkers();
    if (!leafletMap || !markersLayer) return;

    const bounds = [];
    let withCoords = 0;
    for (const loc of localidades) {
      if (typeof loc.latitud !== "number" || typeof loc.longitud !== "number") continue;
      withCoords += 1;
      const isA = selectedA === loc.clave_oficial;
      const isB = selectedB === loc.clave_oficial;
      const marker = window.L.circleMarker([loc.latitud, loc.longitud], {
        radius: isA || isB ? 9 : 6,
        color: isB ? "#c76d0a" : "#092a49",
        weight: isA || isB ? 3 : 2,
        fillColor: isB ? "#f59e0b" : (isA ? "#079baa" : "#18a8bc"),
        fillOpacity: isA || isB ? 0.95 : 0.78,
      });
      const tipNode = document.createElement("span");
      tipNode.textContent = `${loc.nombre} · ${loc.clave_oficial}`;
      // La localidad A conserva su etiqueta visible aunque el puntero salga del punto.
      marker.bindTooltip(tipNode, { direction: "top", permanent: isA });
      marker.on("click", () => {
        selectLocality(loc.clave_oficial);
      });
      marker.addTo(markersLayer);
      const markerElement = marker.getElement();
      if (markerElement) {
        markerElement.setAttribute("role", "button");
        markerElement.setAttribute("aria-label", `Seleccionar ${loc.nombre} (CVEGEO ${loc.clave_oficial})`);
        markerElement.setAttribute("tabindex", "0");
        markerElement.addEventListener("keydown", (event) => {
          if (event.repeat || (event.key !== "Enter" && event.key !== " " && event.key !== "Spacebar")) return;
          event.preventDefault();
          event.stopPropagation();
          marker.fire("click");
        });
      }
      markerByCvegeo.set(loc.clave_oficial, marker);
      bounds.push([loc.latitud, loc.longitud]);
    }

    if (mapOverlay) mapOverlay.hidden = true;
    if (mapBadgeText) mapBadgeText.textContent = `CELAYA · 11007 · ${withCoords} CON COORDENADAS`;
    if (mapCountEl) {
      mapCountEl.textContent = `${localidades.length} localidades en lista · ${withCoords} con coordenadas válidas`;
    }

    if (bounds.length === 0) return;
    leafletMap.invalidateSize();
    const focusMarker = focusCvegeo ? markerByCvegeo.get(focusCvegeo) : null;
    if (focusMarker) {
      // Centrar la localidad elegida sin alejar más de lo necesario.
      leafletMap.setView(focusMarker.getLatLng(), Math.max(leafletMap.getZoom(), 13));
      focusMarker.bringToFront();
    } else {
      leafletMap.fitBounds(bounds, { padding: [28, 28], maxZoom: 13 });
    }
  }

  function clearTextChildren(el) {
    if (!el) return;
    while (el.firstChild) el.removeChild(el.firstChild);
  }

  function renderEmptyDetail(message = "Sin datos cargados") {
    if (detalleMeta) detalleMeta.hidden = true;
    if (detalleFuentes) {
      clearTextChildren(detalleFuentes);
      detalleFuentes.hidden = true;
    }
    if (!detalleTbody) return;
    clearTextChildren(detalleTbody);
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 5;
    td.textContent = message;
    tr.appendChild(td);
    detalleTbody.appendChild(tr);
  }

  function renderEmptyComparison() {
    if (compWrap) compWrap.hidden = true;
    if (compTbody) clearTextChildren(compTbody);
    if (compFuentes) {
      clearTextChildren(compFuentes);
      compFuentes.hidden = true;
    }
  }

  function resetAllData(overlayMessage = "Inicia sesión para consultar el catálogo.") {
    abortAllRequests();
    allLocalidades = [];
    selectedA = null;
    selectedB = null;
    clearMapMarkers();

    if (sessionBar) sessionBar.hidden = true;
    if (sessionNombre) sessionNombre.textContent = "—";
    if (sessionRol) sessionRol.textContent = "—";
    if (searchInput) searchInput.value = "";
    if (catalogSummary) catalogSummary.textContent = "Catálogo de localidades";
    if (catalogList) {
      clearTextChildren(catalogList);
      const p = document.createElement("p");
      p.className = "consulta-empty-note";
      p.textContent = overlayMessage;
      catalogList.appendChild(p);
    }
    for (const sel of [selectorA, selectorB]) {
      if (!sel) continue;
      clearTextChildren(sel);
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "Sin catálogo cargado";
      sel.appendChild(opt);
    }
    if (mapOverlay) mapOverlay.hidden = false;
    if (mapOverlayText) mapOverlayText.textContent = overlayMessage;
    if (mapBadgeText) mapBadgeText.textContent = "CELAYA · 11007 · SIN DATOS";
    if (mapCountEl) mapCountEl.textContent = "Sin datos cargados";

    renderEmptyDetail("Sin datos cargados");
    renderEmptyComparison();
    setControlsEnabled(false);
  }

  function formatValor(obs) {
    if (!obs) return "Sin registro para el periodo";
    if (obs.estado === "DISPONIBLE" && obs.valor !== null && obs.valor !== undefined) {
      // BigInt (> 2^53) llega exacto desde parseJsonExacto; Number solo para enteros seguros.
      return (typeof obs.valor === "bigint" ? obs.valor : Number(obs.valor)).toLocaleString("es-MX");
    }
    return "—";
  }

  function renderSourcesBox(container, fuentes, periodo) {
    if (!container) return;
    clearTextChildren(container);
    if (!Array.isArray(fuentes) || fuentes.length === 0) {
      container.hidden = true;
      return;
    }
    const title = document.createElement("strong");
    title.textContent = `Fuentes citadas (año de datos: ${periodo})`;
    container.appendChild(title);

    const ul = document.createElement("ul");
    for (const f of fuentes) {
      const li = document.createElement("li");
      const fecha = f.fecha_consulta ? ` · Fecha de consulta: ${f.fecha_consulta}` : "";
      li.textContent = `${f.codigo} — ${f.institucion}: ${f.titulo} (${f.edicion})${fecha}`;
      ul.appendChild(li);
    }
    container.appendChild(ul);
    container.hidden = false;
  }

  function renderCatalogList(localidades) {
    if (!catalogList) return;
    clearTextChildren(catalogList);
    if (catalogSummary) {
      catalogSummary.textContent = `${localidades.length} localidad${localidades.length === 1 ? "" : "es"}`;
    }

    if (localidades.length === 0) {
      const p = document.createElement("p");
      p.className = "consulta-empty-note";
      p.textContent = "No se encontraron localidades para el filtro actual.";
      catalogList.appendChild(p);
      return;
    }

    for (const loc of localidades) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "consulta-loc-item" + (selectedA === loc.clave_oficial ? " is-selected" : "");
      btn.dataset.cvegeo = loc.clave_oficial;
      btn.setAttribute("role", "listitem");
      btn.setAttribute("aria-pressed", selectedA === loc.clave_oficial ? "true" : "false");

      const left = document.createElement("span");
      left.className = "consulta-loc-name";
      const strong = document.createElement("strong");
      strong.textContent = loc.nombre;
      const sub = document.createElement("small");
      sub.textContent = loc.municipio;
      left.appendChild(strong);
      left.appendChild(sub);

      const right = document.createElement("span");
      right.className = "consulta-loc-meta";
      const code = document.createElement("code");
      code.textContent = loc.clave_oficial;
      right.appendChild(code);

      if (loc.latitud === null || loc.longitud === null) {
        const noCoord = document.createElement("span");
        noCoord.className = "status-pill status-pill-warn";
        noCoord.textContent = "Sin coordenadas";
        right.appendChild(noCoord);
      }

      btn.appendChild(left);
      btn.appendChild(right);
      btn.addEventListener("click", () => selectLocality(loc.clave_oficial));
      catalogList.appendChild(btn);
    }
  }

  function populateCompareSelectors(localidades) {
    const syncSelect = (sel, currentVal, disabledVal) => {
      if (!sel) return;
      clearTextChildren(sel);
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = localidades.length ? "Selecciona una localidad…" : "Sin localidades";
      sel.appendChild(placeholder);
      for (const loc of localidades) {
        const opt = document.createElement("option");
        opt.value = loc.clave_oficial;
        opt.textContent = `${loc.nombre} (${loc.clave_oficial})`;
        if (disabledVal && loc.clave_oficial === disabledVal) {
          opt.disabled = true;
        }
        sel.appendChild(opt);
      }
      sel.value = currentVal && localidades.some((l) => l.clave_oficial === currentVal) ? currentVal : "";
    };

    syncSelect(selectorA, selectedA, selectedB);
    syncSelect(selectorB, selectedB, selectedA);
  }

  function updateUrlLocality(cvegeo) {
    if (!CVEGEO_RE.test(cvegeo || "")) return;
    const url = new URL(window.location.href);
    url.searchParams.set("localidad", cvegeo);
    window.history.replaceState(null, "", `${url.pathname}${url.search}`);
  }

  function readPeriodo() {
    const raw = Number(periodoInput?.value ?? "2020");
    return Number.isInteger(raw) && raw >= 1900 && raw <= 2100 ? raw : null;
  }

  function invalidarConsultasPeriodo() {
    if (detailCtrl) {
      detailCtrl.abort();
      detailCtrl = null;
    }
    detailSeq += 1;
    if (compareCtrl) {
      compareCtrl.abort();
      compareCtrl = null;
    }
    compareSeq += 1;
    cancelPdfDownload();
    setStatus("");
  }

  function mostrarErrorPeriodo() {
    invalidarConsultasPeriodo();
    if (periodoInput) periodoInput.setAttribute("aria-invalid", "true");
    if (compareBtn) compareBtn.disabled = true;
    syncPdfButtons();
    renderEmptyDetail(MENSAJE_PERIODO_INVALIDO);
    renderEmptyComparison();
    setError(MENSAJE_PERIODO_INVALIDO);
  }

  function limpiarErrorPeriodo() {
    if (periodoInput) periodoInput.removeAttribute("aria-invalid");
    if (compareBtn) compareBtn.disabled = !currentUser;
    if (errorEl?.textContent === MENSAJE_PERIODO_INVALIDO) setError("");
    syncPdfButtons();
  }

  async function handleAuthApiFailure(status) {
    if (status === 401) {
      resetAllData("La sesión no es válida o expiró. Inicia sesión nuevamente.");
      if (authRequiredBox) authRequiredBox.hidden = false;
      setError("Tu sesión expiró o requiere autenticación (401).");
      return true;
    }
    if (status === 403) {
      resetAllData("Cuenta autenticada sin permisos en Consulta Territorial.");
      if (authForbiddenBox) authForbiddenBox.hidden = false;
      setError("");
      return true;
    }
    if (status === 503) {
      setError("Servicio de identidad o base de datos temporalmente no disponible (503).", true);
      return true;
    }
    return false;
  }

  async function loadCatalog(queryText = "") {
    if (!currentUser) return;
    if (catalogCtrl) catalogCtrl.abort();
    catalogSeq += 1;
    const seq = catalogSeq;
    const controller = new AbortController();
    catalogCtrl = controller;

    setError("");
    setStatus("Consultando catálogo de localidades…");

    const trimmed = queryText.trim();
    const url = trimmed
      ? `${apiBase}/localidades?q=${encodeURIComponent(trimmed)}`
      : `${apiBase}/localidades`;

    try {
      const { ok, status, payload } = await apiFetchJson(url, currentUser, controller.signal);
      if (seq !== catalogSeq || controller.signal.aborted) return;

      if (!ok) {
        setStatus("");
        if (await handleAuthApiFailure(status)) return;
        setError(payload?.message || `No se pudo consultar el catálogo (HTTP ${status}).`, true);
        return;
      }

      const localidades = Array.isArray(payload?.localidades) ? payload.localidades : [];
      if (!trimmed) {
        allLocalidades = localidades;
        populateCompareSelectors(allLocalidades);
      }

      setStatus("");
      renderCatalogList(localidades);
      renderMapMarkers(localidades);

      const urlCvegeo = new URLSearchParams(window.location.search).get("localidad") || "";
      if (!selectedA && CVEGEO_RE.test(urlCvegeo) && localidades.some((l) => l.clave_oficial === urlCvegeo)) {
        selectLocality(urlCvegeo);
      }
    } catch (err) {
      if (seq !== catalogSeq || controller.signal.aborted) return;
      setStatus("");
      setError("No fue posible conectar con la API del catálogo.", true);
    } finally {
      if (catalogCtrl === controller) catalogCtrl = null;
    }
  }

  async function loadDetail(cvegeo) {
    if (!currentUser || !CVEGEO_RE.test(cvegeo)) return;
    if (detailCtrl) detailCtrl.abort();
    detailCtrl = null;
    detailSeq += 1;
    const seq = detailSeq;
    const periodo = readPeriodo();
    if (periodo === null) {
      mostrarErrorPeriodo();
      return;
    }
    const controller = new AbortController();
    detailCtrl = controller;

    if (detallePeriodoBadge) detallePeriodoBadge.textContent = `Periodo: ${periodo}`;
    setError("");
    renderEmptyDetail("Consultando indicadores de la localidad…");

    const url = `${apiBase}/localidades/${encodeURIComponent(cvegeo)}?periodo=${encodeURIComponent(String(periodo))}`;

    try {
      const { ok, status, payload } = await apiFetchJson(url, currentUser, controller.signal);
      if (seq !== detailSeq || controller.signal.aborted) return;

      if (!ok) {
        if (await handleAuthApiFailure(status)) return;
        renderEmptyDetail(payload?.message || `Sin detalle disponible (HTTP ${status}).`);
        return;
      }

      const loc = payload?.localidad;
      const obsList = Array.isArray(payload?.observaciones) ? payload.observaciones : [];

      if (detalleMeta && loc) {
        detalleMeta.hidden = false;
        if (detalleNombre) detalleNombre.textContent = `${loc.nombre} (${loc.municipio})`;
        if (detalleCvegeo) detalleCvegeo.textContent = `CVEGEO: ${loc.clave_oficial}`;
        if (detalleCoords) {
          detalleCoords.textContent =
            typeof loc.latitud === "number" && typeof loc.longitud === "number"
              ? `Coordenadas: ${loc.latitud.toFixed(6)}, ${loc.longitud.toFixed(6)}`
              : "Coordenadas no registradas";
        }
      }

      if (detalleTbody) {
        clearTextChildren(detalleTbody);
        if (obsList.length === 0) {
          renderEmptyDetail(`No hay observaciones registradas para el periodo ${periodo}.`);
        } else {
          for (const obs of obsList) {
            const tr = document.createElement("tr");

            const tdInd = document.createElement("td");
            const strong = document.createElement("strong");
            strong.textContent = obs.indicador;
            tdInd.appendChild(strong);

            const tdUni = document.createElement("td");
            tdUni.textContent = `${obs.unidad} · ${obs.universo}`;

            const tdPer = document.createElement("td");
            tdPer.textContent = String(obs.periodo);

            const tdVal = document.createElement("td");
            const valStrong = document.createElement("strong");
            valStrong.textContent = formatValor(obs);
            const pill = document.createElement("span");
            pill.className = obs.estado === "DISPONIBLE" ? "status-pill" : "status-pill status-pill-warn";
            pill.textContent = obs.estado;
            tdVal.appendChild(valStrong);
            tdVal.appendChild(document.createTextNode(" "));
            tdVal.appendChild(pill);
            if (obs.nota) {
              const note = document.createElement("small");
              note.className = "consulta-obs-note";
              note.textContent = obs.nota;
              tdVal.appendChild(note);
            }

            const tdF = document.createElement("td");
            tdF.textContent = obs.fuente;

            tr.append(tdInd, tdUni, tdPer, tdVal, tdF);
            detalleTbody.appendChild(tr);
          }
        }
      }

      renderSourcesBox(detalleFuentes, payload?.fuentes || [], payload?.periodo ?? periodo);
    } catch {
      if (seq !== detailSeq || controller.signal.aborted) return;
      renderEmptyDetail("Error de red al consultar el detalle de la localidad.");
    } finally {
      if (detailCtrl === controller) detailCtrl = null;
    }
  }

  async function loadComparison() {
    if (!currentUser) return;
    if (compareCtrl) compareCtrl.abort();
    compareCtrl = null;
    compareSeq += 1;
    const seq = compareSeq;
    const periodo = readPeriodo();
    if (periodo === null) {
      mostrarErrorPeriodo();
      return;
    }
    const a = selectorA?.value || "";
    const b = selectorB?.value || "";
    if (!CVEGEO_RE.test(a) || !CVEGEO_RE.test(b)) {
      setError("Selecciona dos localidades válidas (A y B) para comparar.");
      return;
    }
    if (a === b) {
      setError("Las localidades A y B deben ser distintas.");
      return;
    }

    const controller = new AbortController();
    compareCtrl = controller;

    selectedA = a;
    selectedB = b;
    renderMapMarkers(allLocalidades);
    setError("");
    setStatus("Consultando comparación A/B…");

    const url = `${apiBase}/comparaciones?localidad_a=${encodeURIComponent(a)}&localidad_b=${encodeURIComponent(b)}&periodo=${encodeURIComponent(String(periodo))}`;

    try {
      const { ok, status, payload } = await apiFetchJson(url, currentUser, controller.signal);
      if (seq !== compareSeq || controller.signal.aborted) return;

      setStatus("");
      if (!ok) {
        if (await handleAuthApiFailure(status)) return;
        renderEmptyComparison();
        setError(payload?.message || `No se pudo realizar la comparación (HTTP ${status}).`);
        return;
      }

      if (compHeadA && payload?.localidad_a) {
        compHeadA.textContent = `${payload.localidad_a.nombre} (${payload.localidad_a.clave_oficial})`;
      }
      if (compHeadB && payload?.localidad_b) {
        compHeadB.textContent = `${payload.localidad_b.nombre} (${payload.localidad_b.clave_oficial})`;
      }

      if (compTbody) {
        clearTextChildren(compTbody);
        const rows = Array.isArray(payload?.indicadores) ? payload.indicadores : [];
        for (const row of rows) {
          const tr = document.createElement("tr");

          const tdInd = document.createElement("td");
          const s = document.createElement("strong");
          s.textContent = row.indicador.clave;
          const u = document.createElement("small");
          u.className = "consulta-obs-note";
          u.textContent = `${row.indicador.unidad} · ${row.indicador.universo}`;
          tdInd.append(s, u);

          const buildSide = (obs) => {
            const td = document.createElement("td");
            if (!obs) {
              const missing = document.createElement("span");
              missing.className = "status-pill status-pill-warn";
              missing.textContent = "Sin registro para el periodo";
              td.appendChild(missing);
              return td;
            }
            const val = document.createElement("strong");
            val.textContent = formatValor(obs);
            const pill = document.createElement("span");
            pill.className = obs.estado === "DISPONIBLE" ? "status-pill" : "status-pill status-pill-warn";
            pill.textContent = obs.estado;
            td.append(val, document.createTextNode(" "), pill);
            if (obs.nota) {
              const n = document.createElement("small");
              n.className = "consulta-obs-note";
              n.textContent = obs.nota;
              td.appendChild(n);
            }
            return td;
          };

          tr.append(tdInd, buildSide(row.a), buildSide(row.b));
          compTbody.appendChild(tr);
        }
      }

      if (compWrap) compWrap.hidden = false;
      renderSourcesBox(compFuentes, payload?.fuentes || [], payload?.periodo ?? periodo);
    } catch {
      if (seq !== compareSeq || controller.signal.aborted) return;
      setStatus("");
      setError("Error de red al consultar la comparación A/B.", true);
    } finally {
      if (compareCtrl === controller) compareCtrl = null;
    }
  }

  function triggerSafeBlobDownload(blob, filename) {
    const objUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = objUrl;
    link.download = filename;
    link.rel = "noopener";
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(objUrl), 1000);
  }

  async function downloadPdf({ url, filename, isStillValid }) {
    if (!currentUser) return;
    cancelPdfDownload();
    const seq = pdfSeq;
    const expectedUid = currentUid;
    const controller = new AbortController();
    pdfCtrl = controller;
    pdfBusy = true;
    syncPdfButtons();
    setError("");
    setStatus("Generando ficha PDF en el servidor…");

    try {
      const { ok, status, payload, blob } = await apiFetchPdf(url, currentUser, controller.signal);
      if (seq !== pdfSeq || controller.signal.aborted || !currentUser || currentUid !== expectedUid || !isStillValid()) {
        return;
      }

      setStatus("");
      if (!ok || !blob) {
        if (await handleAuthApiFailure(status)) return;
        setError(payload?.message || `No se pudo descargar la ficha PDF (HTTP ${status}).`);
        return;
      }

      triggerSafeBlobDownload(blob, filename);
    } catch {
      if (seq !== pdfSeq || controller.signal.aborted) return;
      setStatus("");
      setError("Error de red al descargar la ficha PDF.");
    } finally {
      if (pdfCtrl === controller) {
        pdfCtrl = null;
        pdfBusy = false;
        syncPdfButtons();
      }
    }
  }

  function downloadIndividualPdf() {
    const cvegeo = selectedA || "";
    if (!CVEGEO_RE.test(cvegeo)) {
      setError("Selecciona una localidad válida para descargar su ficha PDF.");
      return;
    }
    const periodo = readPeriodo();
    if (periodo === null) {
      mostrarErrorPeriodo();
      return;
    }
    const url = `${apiBase}/fichas/localidades/${encodeURIComponent(cvegeo)}/pdf?periodo=${encodeURIComponent(String(periodo))}`;
    const filename = `ficha-${cvegeo}-${periodo}.pdf`;
    downloadPdf({
      url,
      filename,
      isStillValid: () => selectedA === cvegeo && readPeriodo() === periodo,
    });
  }

  function downloadComparacionPdf() {
    const a = selectorA?.value || "";
    const b = selectorB?.value || "";
    if (!CVEGEO_RE.test(a) || !CVEGEO_RE.test(b) || a === b) {
      setError("Selecciona dos localidades distintas (A y B) para descargar la ficha comparativa PDF.");
      return;
    }
    const periodo = readPeriodo();
    if (periodo === null) {
      mostrarErrorPeriodo();
      return;
    }
    const url = `${apiBase}/fichas/comparacion/pdf?localidad_a=${encodeURIComponent(a)}&localidad_b=${encodeURIComponent(b)}&periodo=${encodeURIComponent(String(periodo))}`;
    const filename = `ficha-comparacion-${a}-${b}-${periodo}.pdf`;
    downloadPdf({
      url,
      filename,
      isStillValid: () => selectorA?.value === a && selectorB?.value === b && readPeriodo() === periodo,
    });
  }

  function selectLocality(cvegeo) {
    cancelPdfDownload();
    selectedA = cvegeo;
    updateUrlLocality(cvegeo);
    populateCompareSelectors(allLocalidades);
    syncPdfButtons();
    renderCatalogList(
      searchInput && searchInput.value.trim()
        ? allLocalidades.filter((l) =>
            l.nombre.toLowerCase().includes(searchInput.value.trim().toLowerCase()) ||
            l.clave_oficial.includes(searchInput.value.trim())
          )
        : allLocalidades
    );
    renderMapMarkers(allLocalidades, cvegeo);
    loadDetail(cvegeo);
  }

  async function activateSession(user) {
    resetAllData("Verificando sesión…");
    currentUser = user;
    currentUid = user.uid || user.email || "";

    sessionSeq += 1;
    const seq = sessionSeq;
    const controller = new AbortController();
    sessionCtrl = controller;

    if (authRequiredBox) authRequiredBox.hidden = true;
    if (authForbiddenBox) authForbiddenBox.hidden = true;
    setError("");
    setStatus("Verificando identidad en el servidor…");

    try {
      const { ok, status, payload } = await apiFetchJson(perfilUrl, user, controller.signal);
      if (seq !== sessionSeq || controller.signal.aborted) return;

      if (!ok) {
        setStatus("");
        await handleAuthApiFailure(status);
        return;
      }

      if (sessionBar) sessionBar.hidden = false;
      if (sessionNombre) sessionNombre.textContent = payload?.nombre || payload?.correo || "Usuario";
      if (sessionRol) sessionRol.textContent = payload?.rol || "—";
      setControlsEnabled(true);
      await loadCatalog("");
    } catch {
      if (seq !== sessionSeq || controller.signal.aborted) return;
      setStatus("");
      setError("No se pudo verificar la identidad con el servidor.", true);
    } finally {
      if (sessionCtrl === controller) sessionCtrl = null;
    }
  }

  async function handleSignOut() {
    resetAllData("Sesión cerrada. Inicia sesión para consultar el catálogo.");
    currentUser = null;
    currentUid = null;
    if (authForbiddenBox) authForbiddenBox.hidden = true;
    if (authRequiredBox) authRequiredBox.hidden = false;
    setError("");
    setStatus("");
    try {
      if (authMod && authInstance) {
        await authMod.signOut(authInstance);
      }
    } catch {
      setError("El estado local se limpió, aunque no se confirmó el cierre con el proveedor.");
    }
  }

  if (signoutBtn) signoutBtn.addEventListener("click", handleSignOut);
  if (signoutForbiddenBtn) signoutForbiddenBtn.addEventListener("click", handleSignOut);
  if (retryBtn) {
    retryBtn.addEventListener("click", () => {
      if (currentUser) activateSession(currentUser);
    });
  }

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      if (!currentUser) return;
      if (searchTimer) clearTimeout(searchTimer);
      const q = searchInput.value;
      searchTimer = setTimeout(() => {
        loadCatalog(q);
      }, 200);
    });
  }

  if (periodoInput) {
    periodoInput.addEventListener("input", () => {
      const valido = readPeriodo() !== null;
      invalidarConsultasPeriodo();
      if (compareBtn) compareBtn.disabled = !currentUser || !valido;
      syncPdfButtons();
      if (!valido) {
        mostrarErrorPeriodo();
        return;
      }
      limpiarErrorPeriodo();
      renderEmptyDetail("Confirma el periodo para actualizar la consulta.");
      renderEmptyComparison();
      setStatus("Confirma el periodo para actualizar la consulta.");
    });

    periodoInput.addEventListener("change", () => {
      cancelPdfDownload();
      if (!currentUser) return;
      if (readPeriodo() === null) {
        mostrarErrorPeriodo();
        return;
      }
      limpiarErrorPeriodo();
      if (selectedA) loadDetail(selectedA);
      if (selectorA?.value && selectorB?.value && selectorA.value !== selectorB.value) {
        loadComparison();
      }
    });
  }

  if (selectorA) {
    selectorA.addEventListener("change", () => {
      cancelPdfDownload();
      selectedA = selectorA.value || null;
      setError("");
      populateCompareSelectors(allLocalidades);
      syncPdfButtons();
    });
  }
  if (selectorB) {
    selectorB.addEventListener("change", () => {
      cancelPdfDownload();
      selectedB = selectorB.value || null;
      setError("");
      populateCompareSelectors(allLocalidades);
      syncPdfButtons();
    });
  }
  if (compareBtn) {
    compareBtn.addEventListener("click", loadComparison);
  }
  if (pdfLocalidadBtn) {
    pdfLocalidadBtn.addEventListener("click", downloadIndividualPdf);
  }
  if (pdfComparacionBtn) {
    pdfComparacionBtn.addEventListener("click", downloadComparacionPdf);
  }

  setControlsEnabled(false);

  if (firebaseConfig) {
    setStatus("Inicializando sesión…");
    (async () => {
      try {
        const session = await initFirebaseSession(firebaseConfig);
        authInstance = session.auth;
        authMod = session.authMod;

        authMod.onAuthStateChanged(authInstance, (user) => {
          syncHeaderSession(Boolean(user));
          if (!user) {
            currentUser = null;
            currentUid = null;
            resetAllData("Inicia sesión para consultar el catálogo.");
            if (authForbiddenBox) authForbiddenBox.hidden = true;
            if (authRequiredBox) authRequiredBox.hidden = false;
            setStatus("");
            return;
          }
          const nextUid = user.uid || user.email || "";
          if (currentUid && currentUid !== nextUid) {
            resetAllData("Cambiando de identidad…");
          }
          activateSession(user);
        });
      } catch {
        resetAllData("No fue posible inicializar el proveedor de identidad.");
        setStatus("");
        setError("No se pudo cargar el SDK de autenticación en este navegador.");
      }
    })();
  }
}
