/* Cliente modular de administración (catálogos, observaciones e importación CSV).
   - Reutiliza el proveedor único ./firebase-sesion.js (sin duplicar Firebase ni exponer tokens).
   - Verifica rol `administrador` desde GET /api/v1/perfil en servidor; nunca confía en cliente.
   - Cancela todas las solicitudes en curso y borra estado/DOM al cerrar o cambiar de cuenta.
   - Renderizado estricto vía textContent (cero innerHTML, anti-XSS). */

import {
  syncHeaderSession,
  apiFetchJson,
  apiRequestJson,
  apiUploadMultipart,
  initFirebaseSession,
  parseFirebaseConfig,
} from "./firebase-sesion.js";
import { CVEGEO_RE, CLAVE_RE, enteroExacto, validarCoordenadas, patchLocalidad, enlaceSeguro } from "./admin-entrada.js";

const root = document.getElementById("main-content");
if (root) {
  const apiBase = (root.dataset.apiBase || "/api/v1").replace(/\/$/, "");
  const perfilUrl = root.dataset.perfilUrl || `${apiBase}/perfil`;
  const firebaseConfig = parseFirebaseConfig(root.dataset.firebaseConfig || "");

  const sessionBar = root.querySelector("[data-admin-session]");
  const sessionNombre = root.querySelector("[data-admin-nombre]");
  const sessionRol = root.querySelector("[data-admin-rol]");
  const signoutBtn = root.querySelector("[data-admin-signout]");
  const signoutForbiddenBtn = root.querySelector("[data-admin-signout-forbidden]");

  const authRequiredBox = root.querySelector("[data-admin-auth-required]");
  const forbiddenBox = root.querySelector("[data-admin-forbidden]");
  const statusEl = root.querySelector("[data-admin-status]");
  const errorEl = root.querySelector("[data-admin-error]");
  const errorDetailsBox = root.querySelector("[data-admin-error-details]");

  const confirmBox = root.querySelector("[data-admin-confirm]");
  const confirmText = root.querySelector("[data-admin-confirm-text]");
  const confirmYes = root.querySelector("[data-admin-confirm-yes]");
  const confirmNo = root.querySelector("[data-admin-confirm-no]");

  const tabs = Array.from(root.querySelectorAll("[data-admin-tab]"));
  const panels = Array.from(root.querySelectorAll("[data-admin-panel]"));
  const controls = Array.from(root.querySelectorAll("[data-admin-control]"));

  const obsForm = root.querySelector("[data-form-observacion]");
  const obsLocalidad = document.getElementById("obs-localidad");
  const obsIndicador = document.getElementById("obs-indicador");
  const obsPeriodo = document.getElementById("obs-periodo");
  const obsEstado = document.getElementById("obs-estado");
  const obsValor = document.getElementById("obs-valor");
  const obsFuente = document.getElementById("obs-fuente");
  const obsNota = document.getElementById("obs-nota");
  const obsPatchBtn = root.querySelector("[data-btn-obs-patch]");
  const obsDeleteBtn = root.querySelector("[data-btn-obs-delete]");

  const csvForm = root.querySelector("[data-form-csv]");
  const csvArchivo = document.getElementById("csv-archivo");

  const locForm = root.querySelector("[data-form-localidad]");
  const locCvegeo = document.getElementById("loc-cvegeo");
  const locNombre = document.getElementById("loc-nombre");
  const locMunicipio = document.getElementById("loc-municipio");
  const locLat = document.getElementById("loc-lat");
  const locLon = document.getElementById("loc-lon");
  const locPatchBtn = root.querySelector("[data-btn-loc-patch]");
  const locBorrarCoords = document.getElementById("loc-borrar-coords");

  const indForm = root.querySelector("[data-form-indicador]");
  const indClave = document.getElementById("ind-clave");
  const indDescripcion = document.getElementById("ind-descripcion");
  const indUnidad = document.getElementById("ind-unidad");
  const indUniverso = document.getElementById("ind-universo");
  const indPatchBtn = root.querySelector("[data-btn-ind-patch]");

  const fueForm = root.querySelector("[data-form-fuente]");
  const fueCodigo = document.getElementById("fue-codigo");
  const fueInstitucion = document.getElementById("fue-institucion");
  const fueTitulo = document.getElementById("fue-titulo");
  const fueEnlace = document.getElementById("fue-enlace");
  const fueEdicion = document.getElementById("fue-edicion");
  const fueFecha = document.getElementById("fue-fecha");
  const fuePatchBtn = root.querySelector("[data-btn-fue-patch]");

  const locTbody = root.querySelector("[data-admin-localidades-tbody]");
  const indTbody = root.querySelector("[data-admin-indicadores-tbody]");
  const fueTbody = root.querySelector("[data-admin-fuentes-tbody]");

  let authInstance = null;
  let authMod = null;
  let currentUser = null;
  let currentUid = null;
  let isAdmin = false;

  let activeCtrl = null;
  let opSeq = 0;
  let pendingDeleteAction = null;
  let confirmReturnFocus = null;

  function clearChildren(el) {
    if (!el) return;
    while (el.firstChild) el.removeChild(el.firstChild);
  }

  function setStatus(msg) {
    if (!statusEl) return;
    statusEl.textContent = msg || "";
    statusEl.hidden = !msg;
  }

  function setError(msg, details = null) {
    if (msg) setStatus("");
    if (errorEl) {
      errorEl.textContent = msg || "";
      errorEl.hidden = !msg;
    }
    if (!errorDetailsBox) return;
    clearChildren(errorDetailsBox);
    if (!Array.isArray(details) || details.length === 0) {
      errorDetailsBox.hidden = true;
      return;
    }
    const ul = document.createElement("ul");
    for (const item of details) {
      const li = document.createElement("li");
      if (item && typeof item === "object") {
        if ("fila" in item) {
          li.textContent = `Fila ${item.fila} · ${item.columna || "campo"} (${item.codigo || "ERROR"}): ${item.mensaje || item.msg || ""}`;
        } else {
          const loc = Array.isArray(item.loc) ? item.loc.join(".") : (item.loc || "campo");
          li.textContent = `${loc}: ${item.msg || item.mensaje || JSON.stringify(item)}`;
        }
      } else {
        li.textContent = String(item);
      }
      ul.appendChild(li);
    }
    errorDetailsBox.appendChild(ul);
    errorDetailsBox.hidden = false;
  }

  function setControlsEnabled(enabled) {
    for (const el of controls) {
      el.disabled = !enabled;
      if (enabled) el.removeAttribute("aria-disabled");
      else el.setAttribute("aria-disabled", "true");
    }
  }

  function hideConfirm() {
    const abierto = confirmBox && !confirmBox.hidden;
    pendingDeleteAction = null;
    if (confirmBox) confirmBox.hidden = true;
    if (confirmText) confirmText.textContent = "—";
    const volver = confirmReturnFocus;
    confirmReturnFocus = null;
    if (abierto && volver && document.contains(volver) && !volver.disabled) volver.focus();
  }

  function askConfirm(message, onConfirm, confirmLabel = "Confirmar baja") {
    setStatus("");
    setError("");
    confirmReturnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    pendingDeleteAction = onConfirm;
    if (confirmText) confirmText.textContent = message;
    if (confirmYes) confirmYes.textContent = confirmLabel;
    if (confirmBox) confirmBox.hidden = false;
    // Foco inicial en la opción segura: Enter no ejecuta la baja por accidente.
    confirmNo?.focus();
  }

  function abortInFlight() {
    if (activeCtrl) {
      activeCtrl.abort();
      activeCtrl = null;
    }
    opSeq += 1;
  }

  function renderEmptyRow(tbody, cols, msg) {
    if (!tbody) return;
    clearChildren(tbody);
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = cols;
    td.textContent = msg;
    tr.appendChild(td);
    tbody.appendChild(tr);
  }

  function resetAllState() {
    abortInFlight();
    hideConfirm();
    isAdmin = false;
    setControlsEnabled(false);

    if (sessionBar) sessionBar.hidden = true;
    if (sessionNombre) sessionNombre.textContent = "—";
    if (sessionRol) sessionRol.textContent = "—";

    for (const sel of [obsLocalidad, obsIndicador, obsFuente]) {
      if (!sel) continue;
      clearChildren(sel);
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "Sin catálogo cargado";
      sel.appendChild(opt);
    }
    if (obsValor) obsValor.value = "";
    if (obsNota) obsNota.value = "";
    if (csvArchivo) csvArchivo.value = "";
    if (indForm) indForm.reset();
    if (fueForm) fueForm.reset();

    renderEmptyRow(locTbody, 5, "Sin datos cargados.");
    renderEmptyRow(indTbody, 5, "Sin datos cargados.");
    renderEmptyRow(fueTbody, 6, "Sin datos cargados.");
  }

  function populateSelect(sel, items, valueKey, labelFn) {
    if (!sel) return;
    clearChildren(sel);
    const empty = document.createElement("option");
    empty.value = "";
    empty.textContent = items.length ? "Selecciona…" : "Sin registros";
    sel.appendChild(empty);
    for (const it of items) {
      const opt = document.createElement("option");
      opt.value = String(it[valueKey]);
      opt.textContent = labelFn(it);
      sel.appendChild(opt);
    }
  }

  function renderLocalidadesTable(localidades) {
    if (!locTbody) return;
    clearChildren(locTbody);
    if (localidades.length === 0) {
      renderEmptyRow(locTbody, 5, "No hay localidades registradas.");
      return;
    }
    for (const l of localidades) {
      const tr = document.createElement("tr");
      const tdCode = document.createElement("td");
      const code = document.createElement("code");
      code.textContent = l.clave_oficial;
      tdCode.appendChild(code);

      const tdName = document.createElement("td");
      tdName.textContent = l.nombre;

      const tdMun = document.createElement("td");
      tdMun.textContent = l.municipio;

      const tdCoord = document.createElement("td");
      tdCoord.textContent =
        typeof l.latitud === "number" && typeof l.longitud === "number"
          ? `${l.latitud}, ${l.longitud}`
          : "Sin coordenadas";

      const tdAct = document.createElement("td");
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "button button-outline button-sm";
      delBtn.textContent = "Eliminar";
      delBtn.addEventListener("click", () => {
        askConfirm(`¿Eliminar la localidad ${l.nombre} (${l.clave_oficial})? Si tiene observaciones asociadas el servidor devolverá 409.`, () => {
          runAdminMutation({
            url: `${apiBase}/admin/localidades/${encodeURIComponent(l.clave_oficial)}`,
            method: "DELETE",
            successMsg: `Localidad ${l.clave_oficial} eliminada.`,
            reloadCatalogs: true,
          });
        });
      });
      tdAct.appendChild(delBtn);

      tr.append(tdCode, tdName, tdMun, tdCoord, tdAct);
      locTbody.appendChild(tr);
    }
  }

  function renderIndicadoresTable(indicadores) {
    if (!indTbody) return;
    clearChildren(indTbody);
    if (indicadores.length === 0) {
      renderEmptyRow(indTbody, 5, "No hay indicadores registrados.");
      return;
    }
    for (const i of indicadores) {
      const tr = document.createElement("tr");
      for (const val of [i.clave, i.descripcion, i.unidad, i.universo]) {
        const td = document.createElement("td");
        td.textContent = val || "—";
        tr.appendChild(td);
      }
      const tdAct = document.createElement("td");
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "button button-outline button-sm";
      delBtn.textContent = "Eliminar";
      delBtn.addEventListener("click", () => {
        askConfirm(`¿Eliminar el indicador ${i.clave}? Si tiene observaciones asociadas el servidor devolverá 409.`, () => {
          runAdminMutation({
            url: `${apiBase}/admin/indicadores/${encodeURIComponent(i.clave)}`,
            method: "DELETE",
            successMsg: `Indicador ${i.clave} eliminado.`,
            reloadCatalogs: true,
          });
        });
      });
      tdAct.appendChild(delBtn);
      tr.appendChild(tdAct);
      indTbody.appendChild(tr);
    }
  }

  function renderFuentesTable(fuentes) {
    if (!fueTbody) return;
    clearChildren(fueTbody);
    if (fuentes.length === 0) {
      renderEmptyRow(fueTbody, 6, "No hay fuentes registradas.");
      return;
    }
    for (const f of fuentes) {
      const tr = document.createElement("tr");
      for (const val of [f.codigo, f.institucion, f.titulo, f.edicion, f.fecha_consulta || "—"]) {
        const td = document.createElement("td");
        td.textContent = val || "—";
        tr.appendChild(td);
      }
      const tdAct = document.createElement("td");
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "button button-outline button-sm";
      delBtn.textContent = "Eliminar";
      delBtn.addEventListener("click", () => {
        askConfirm(`¿Eliminar la fuente ${f.codigo}? Si tiene observaciones asociadas el servidor devolverá 409.`, () => {
          runAdminMutation({
            url: `${apiBase}/admin/fuentes/${encodeURIComponent(f.codigo)}`,
            method: "DELETE",
            successMsg: `Fuente ${f.codigo} eliminada.`,
            reloadCatalogs: true,
          });
        });
      });
      tdAct.appendChild(delBtn);
      tr.appendChild(tdAct);
      fueTbody.appendChild(tr);
    }
  }

  function handleApiError(status, payload) {
    if (status === 401) {
      resetAllState();
      if (authRequiredBox) authRequiredBox.hidden = false;
      setError("Tu sesión expiró o no es válida (401).");
      return;
    }
    if (status === 403) {
      resetAllState();
      if (forbiddenBox) forbiddenBox.hidden = false;
      setError("Operación denegada por el servidor (403): se requiere rol administrador.");
      return;
    }
    if (status === 404) {
      setError(
        payload?.message ||
        "Endpoint o recurso no encontrado (404). Si los endpoints administrativos aún no están integrados en el servidor, esta operación permanecerá pendiente."
      );
      return;
    }
    if (status === 409) {
      setError(payload?.message || "Conflicto de integridad o duplicado (409).");
      return;
    }
    if (status === 413 || status === 415) {
      setError(payload?.message || `Archivo o cuerpo no admitido (HTTP ${status}).`);
      return;
    }
    if (status === 422) {
      setError(payload?.message || "Los datos enviados no superaron la validación (422).", payload?.details || null);
      return;
    }
    if (status === 503) {
      setError("Servicio de identidad o base de datos temporalmente no disponible (503).");
      return;
    }
    setError(payload?.message || `Error inesperado del servidor (HTTP ${status}).`);
  }

  async function loadCatalogs(afterMsg = "") {
    if (!currentUser || !isAdmin) return;
    abortInFlight();
    const seq = opSeq;
    const ctrl = new AbortController();
    activeCtrl = ctrl;
    setError("");
    setStatus("Cargando catálogos desde el servidor…");

    try {
      const [rLoc, rInd, rFue] = await Promise.all([
        apiFetchJson(`${apiBase}/localidades`, currentUser, ctrl.signal),
        apiFetchJson(`${apiBase}/indicadores`, currentUser, ctrl.signal),
        apiFetchJson(`${apiBase}/fuentes`, currentUser, ctrl.signal),
      ]);
      if (seq !== opSeq || ctrl.signal.aborted) return;

      for (const r of [rLoc, rInd, rFue]) {
        if (!r.ok) {
          setStatus("");
          handleApiError(r.status, r.payload);
          return;
        }
      }

      const localidades = Array.isArray(rLoc.payload?.localidades) ? rLoc.payload.localidades : [];
      const indicadores = Array.isArray(rInd.payload?.indicadores) ? rInd.payload.indicadores : [];
      const fuentes = Array.isArray(rFue.payload?.fuentes) ? rFue.payload.fuentes : [];

      populateSelect(obsLocalidad, localidades, "clave_oficial", (l) => `${l.nombre} (${l.clave_oficial})`);
      populateSelect(obsIndicador, indicadores, "clave", (i) => `${i.clave} — ${i.unidad}`);
      populateSelect(obsFuente, fuentes, "codigo", (f) => `${f.codigo} — ${f.institucion}`);

      renderLocalidadesTable(localidades);
      renderIndicadoresTable(indicadores);
      renderFuentesTable(fuentes);
      setStatus(afterMsg);
    } catch {
      if (seq !== opSeq || ctrl.signal.aborted) return;
      setStatus("");
      setError("No se pudieron cargar los catálogos del servidor.");
    } finally {
      if (activeCtrl === ctrl) activeCtrl = null;
    }
  }

  async function runAdminMutation({ url, method, body = null, formData = null, successMsg, reloadCatalogs = false }) {
    if (!currentUser || !isAdmin) return;
    hideConfirm();
    abortInFlight();
    const seq = opSeq;
    const expectedUid = currentUid;
    const ctrl = new AbortController();
    activeCtrl = ctrl;

    setError("");
    setStatus("Enviando solicitud al servidor…");

    try {
      const res = formData
        ? await apiUploadMultipart(url, currentUser, formData, ctrl.signal)
        : await apiRequestJson(url, currentUser, { method, body, signal: ctrl.signal });

      if (seq !== opSeq || ctrl.signal.aborted || !currentUser || currentUid !== expectedUid) return;

      if (!res.ok) {
        setStatus("");
        handleApiError(res.status, res.payload);
        return;
      }

      const finalMsg = typeof successMsg === "function" ? successMsg(res.payload) : successMsg;
      if (reloadCatalogs) {
        await loadCatalogs(finalMsg);
      } else {
        setStatus(finalMsg);
      }
    } catch {
      if (seq !== opSeq || ctrl.signal.aborted) return;
      setStatus("");
      setError("Error de red al comunicarse con el servidor.");
    } finally {
      if (activeCtrl === ctrl) activeCtrl = null;
    }
  }

  function buildObservacionPayload() {
    const cvegeo = obsLocalidad?.value || "";
    const indicador = obsIndicador?.value || "";
    const periodo = Number.parseInt(obsPeriodo?.value || "", 10);
    const estado = obsEstado?.value || "DISPONIBLE";
    const fuente = obsFuente?.value || "";
    const notaRaw = (obsNota?.value || "").trim();
    const valorRaw = (obsValor?.value || "").trim();

    if (!CVEGEO_RE.test(cvegeo) || !indicador || !fuente) {
      setError("Completa localidad (CVEGEO), indicador, periodo y fuente antes de enviar.");
      return null;
    }
    if (!/^[0-9]{4}$/.test((obsPeriodo?.value || "").trim()) || periodo < 1900 || periodo > 2100) {
      setError("El periodo debe ser un año entero entre 1900 y 2100.");
      return null;
    }

    let valor = null;
    if (estado === "DISPONIBLE") {
      if (valorRaw === "") {
        setError("El estado DISPONIBLE exige un valor entero no negativo (0 es válido).");
        return null;
      }
      const exacto = enteroExacto(valorRaw);
      if (exacto.error) {
        setError(exacto.error);
        return null;
      }
      valor = exacto.valor; // BigInt: se serializa como literal decimal exacto (sin pasar por Number).
    } else if (valorRaw !== "") {
      setError("Los estados no disponibles (SIN_DATO, RESERVADO, NO_APLICA) exigen valor vacío (null).");
      return null;
    }

    return {
      cvegeo,
      indicador,
      periodo,
      body: {
        localidad: cvegeo,
        indicador,
        periodo,
        valor,
        estado,
        fuente,
        nota: notaRaw === "" ? null : notaRaw,
      },
    };
  }

  // Tabs accesibles
  function activarPestana(tab, enfocar = false) {
    const target = tab.dataset.adminTab;
    for (const t of tabs) {
      const active = t.dataset.adminTab === target;
      t.classList.toggle("is-active", active);
      t.setAttribute("aria-selected", active ? "true" : "false");
      t.tabIndex = active ? 0 : -1;
    }
    for (const p of panels) {
      p.hidden = p.dataset.adminPanel !== target;
    }
    // Mensajes de otra sección no deben quedar visibles en la nueva.
    hideConfirm();
    setStatus("");
    setError("");
    if (enfocar) tab.focus();
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => activarPestana(tab));
    tab.addEventListener("keydown", (e) => {
      const destino = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
      if (destino === undefined) return;
      e.preventDefault();
      activarPestana(tabs[(destino + tabs.length) % tabs.length], true);
    });
  });

  if (confirmBox) {
    confirmBox.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        hideConfirm();
      }
    });
  }

  if (confirmYes) {
    confirmYes.addEventListener("click", () => {
      const fn = pendingDeleteAction;
      hideConfirm();
      if (typeof fn === "function") fn();
    });
  }
  if (confirmNo) {
    confirmNo.addEventListener("click", hideConfirm);
  }

  // Formularios
  if (obsForm) {
    obsForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const built = buildObservacionPayload();
      if (!built) return;
      runAdminMutation({
        url: `${apiBase}/admin/observaciones`,
        method: "POST",
        body: built.body,
        successMsg: `Observación creada para ${built.cvegeo} (${built.indicador}, ${built.periodo}).`,
      });
    });
  }

  if (obsPatchBtn) {
    obsPatchBtn.addEventListener("click", () => {
      const built = buildObservacionPayload();
      if (!built) return;
      runAdminMutation({
        url: `${apiBase}/admin/observaciones/${encodeURIComponent(built.cvegeo)}/${encodeURIComponent(built.indicador)}/${encodeURIComponent(String(built.periodo))}`,
        method: "PATCH",
        body: { valor: built.body.valor, estado: built.body.estado, fuente: built.body.fuente, nota: built.body.nota },
        successMsg: `Observación actualizada para ${built.cvegeo} (${built.indicador}, ${built.periodo}).`,
      });
    });
  }

  if (obsDeleteBtn) {
    obsDeleteBtn.addEventListener("click", () => {
      const cvegeo = obsLocalidad?.value || "";
      const indicador = obsIndicador?.value || "";
      const periodo = Number.parseInt(obsPeriodo?.value || "", 10);
      if (!CVEGEO_RE.test(cvegeo) || !indicador || !Number.isInteger(periodo)) {
        setError("Selecciona localidad, indicador y periodo para eliminar una observación.");
        return;
      }
      askConfirm(`¿Eliminar la observación ${indicador} (${periodo}) de la localidad ${cvegeo}?`, () => {
        runAdminMutation({
          url: `${apiBase}/admin/observaciones/${encodeURIComponent(cvegeo)}/${encodeURIComponent(indicador)}/${encodeURIComponent(String(periodo))}`,
          method: "DELETE",
          successMsg: `Observación eliminada (${cvegeo}, ${indicador}, ${periodo}).`,
        });
      });
    });
  }

  if (csvForm) {
    csvForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const file = csvArchivo?.files?.[0];
      if (!file) {
        setError("Selecciona un archivo CSV antes de importar.");
        return;
      }
      const fd = new FormData();
      fd.append("archivo", file);
      runAdminMutation({
        url: `${apiBase}/admin/importaciones/observaciones`,
        method: "POST",
        formData: fd,
        successMsg: (payload) => `Importación completada: ${payload?.insertadas ?? 0} observaciones insertadas.`,
      });
    });
  }

  function buildLocalidadPayload() {
    const cvegeo = (locCvegeo?.value || "").trim();
    const nombre = (locNombre?.value || "").trim();
    const municipio = (locMunicipio?.value || "").trim();
    const latRaw = (locLat?.value || "").trim();
    const lonRaw = (locLon?.value || "").trim();
    if (!CVEGEO_RE.test(cvegeo) || !nombre || !municipio) {
      setError("Completa CVEGEO (9 dígitos), nombre y municipio.");
      return null;
    }
    const c = validarCoordenadas(latRaw, lonRaw);
    if (c.error) {
      setError(c.error);
      return null;
    }
    const latitud = c.vacias ? null : c.latitud;
    const longitud = c.vacias ? null : c.longitud;
    return { cvegeo, body: { clave_oficial: cvegeo, nombre, municipio, latitud, longitud } };
  }

  if (locForm) {
    locForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const built = buildLocalidadPayload();
      if (!built) return;
      runAdminMutation({
        url: `${apiBase}/admin/localidades`,
        method: "POST",
        body: built.body,
        successMsg: `Localidad ${built.cvegeo} creada.`,
        reloadCatalogs: true,
      });
    });
  }

  if (locPatchBtn) {
    locPatchBtn.addEventListener("click", () => {
      const cvegeo = (locCvegeo?.value || "").trim();
      if (!CVEGEO_RE.test(cvegeo)) {
        setError("Indica la CVEGEO (9 dígitos) de la localidad a modificar.");
        return;
      }
      const borrar = Boolean(locBorrarCoords?.checked);
      const p = patchLocalidad({
        nombre: locNombre?.value || "",
        municipio: locMunicipio?.value || "",
        latRaw: locLat?.value || "",
        lonRaw: locLon?.value || "",
        borrarCoordenadas: borrar,
      });
      if (p.error) {
        setError(p.error);
        return;
      }
      const enviar = () => runAdminMutation({
        url: `${apiBase}/admin/localidades/${encodeURIComponent(cvegeo)}`,
        method: "PATCH",
        body: p.body,
        successMsg: `Localidad ${cvegeo} actualizada.`,
        reloadCatalogs: true,
      });
      if (borrar) {
        askConfirm(`¿Borrar latitud y longitud de la localidad ${cvegeo}? Quedará «Sin coordenadas».`, () => {
          if (locBorrarCoords) locBorrarCoords.checked = false;
          enviar();
        }, "Confirmar borrado de coordenadas");
        return;
      }
      enviar();
    });
  }

  /** PATCH: envía solo campos con contenido; un campo vacío NO borra el valor guardado. */
  function soloConContenido(campos) {
    const body = {};
    for (const [k, el] of Object.entries(campos)) {
      const v = (el?.value || "").trim();
      if (v !== "") body[k] = v;
    }
    if (Object.keys(body).length === 0) {
      setError("Escribe al menos un campo a modificar (los vacíos se conservan).");
      return null;
    }
    return body;
  }

  function buildIndicadorPayload() {
    const clave = (indClave?.value || "").trim();
    const descripcion = (indDescripcion?.value || "").trim();
    const unidad = (indUnidad?.value || "").trim();
    const universo = (indUniverso?.value || "").trim();
    if (!clave || !descripcion || !unidad || !universo) {
      setError("Completa clave, descripción, unidad y universo del indicador.");
      return null;
    }
    if (!CLAVE_RE.test(clave)) {
      setError("La clave solo admite letras, dígitos, «_», «.» o «-» (sin «/» ni espacios), hasta 50 caracteres.");
      return null;
    }
    return { clave, body: { clave, descripcion, unidad, universo } };
  }

  if (indForm) {
    indForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const built = buildIndicadorPayload();
      if (!built) return;
      runAdminMutation({
        url: `${apiBase}/admin/indicadores`,
        method: "POST",
        body: built.body,
        successMsg: `Indicador ${built.clave} creado.`,
        reloadCatalogs: true,
      });
    });
  }

  if (indPatchBtn) {
    indPatchBtn.addEventListener("click", () => {
      const clave = (indClave?.value || "").trim();
      if (!clave) {
        setError("Indica la clave del indicador a modificar.");
        return;
      }
      const body = soloConContenido({ descripcion: indDescripcion, unidad: indUnidad, universo: indUniverso });
      if (!body) return;
      runAdminMutation({
        url: `${apiBase}/admin/indicadores/${encodeURIComponent(clave)}`,
        method: "PATCH",
        body,
        successMsg: `Indicador ${clave} actualizado.`,
        reloadCatalogs: true,
      });
    });
  }

  function buildFuentePayload() {
    const codigo = (fueCodigo?.value || "").trim();
    const institucion = (fueInstitucion?.value || "").trim();
    const titulo = (fueTitulo?.value || "").trim();
    const enlaceRaw = (fueEnlace?.value || "").trim();
    const edicionRaw = (fueEdicion?.value || "").trim();
    const fecha_consulta = (fueFecha?.value || "").trim();
    if (!codigo || !institucion || !titulo || !fecha_consulta) {
      setError("Completa código, institución, título y fecha de consulta de la fuente.");
      return null;
    }
    if (!CLAVE_RE.test(codigo)) {
      setError("El código solo admite letras, dígitos, «_», «.» o «-» (sin «/» ni espacios), hasta 50 caracteres.");
      return null;
    }
    const enlace = enlaceSeguro(enlaceRaw);
    if (enlace.error) {
      setError(enlace.error);
      return null;
    }
    return {
      codigo,
      body: {
        codigo,
        institucion,
        titulo,
        enlace: enlace.valor,
        edicion: edicionRaw === "" ? null : edicionRaw,
        fecha_consulta,
      },
    };
  }

  if (fueForm) {
    fueForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const built = buildFuentePayload();
      if (!built) return;
      runAdminMutation({
        url: `${apiBase}/admin/fuentes`,
        method: "POST",
        body: built.body,
        successMsg: `Fuente ${built.codigo} creada.`,
        reloadCatalogs: true,
      });
    });
  }

  if (fuePatchBtn) {
    fuePatchBtn.addEventListener("click", () => {
      const codigo = (fueCodigo?.value || "").trim();
      if (!codigo) {
        setError("Indica el código de la fuente a modificar.");
        return;
      }
      if ((fueEnlace?.value || "").trim() !== "" && enlaceSeguro(fueEnlace.value).error) {
        setError(enlaceSeguro(fueEnlace.value).error);
        return;
      }
      const body = soloConContenido({ institucion: fueInstitucion, titulo: fueTitulo, enlace: fueEnlace, edicion: fueEdicion, fecha_consulta: fueFecha });
      if (!body) return;
      runAdminMutation({
        url: `${apiBase}/admin/fuentes/${encodeURIComponent(codigo)}`,
        method: "PATCH",
        body,
        successMsg: `Fuente ${codigo} actualizada.`,
        reloadCatalogs: true,
      });
    });
  }

  async function verifyAdminSession(user) {
    resetAllState();
    currentUser = user;
    currentUid = user.uid || user.email || "";

    const seq = opSeq;
    const ctrl = new AbortController();
    activeCtrl = ctrl;

    if (authRequiredBox) authRequiredBox.hidden = true;
    if (forbiddenBox) forbiddenBox.hidden = true;
    setError("");
    setStatus("Verificando permisos de administrador en el servidor…");

    try {
      const { ok, status, payload } = await apiFetchJson(perfilUrl, user, ctrl.signal);
      if (seq !== opSeq || ctrl.signal.aborted) return;

      if (!ok) {
        setStatus("");
        handleApiError(status, payload);
        return;
      }

      if (payload?.rol !== "administrador") {
        setStatus("");
        isAdmin = false;
        if (forbiddenBox) forbiddenBox.hidden = false;
        setControlsEnabled(false);
        return;
      }

      isAdmin = true;
      if (sessionBar) sessionBar.hidden = false;
      if (sessionNombre) sessionNombre.textContent = payload.nombre || payload.correo || "Administrador";
      if (sessionRol) sessionRol.textContent = payload.rol;
      setControlsEnabled(true);
      await loadCatalogs();
    } catch {
      if (seq !== opSeq || ctrl.signal.aborted) return;
      setStatus("");
      setError("No se pudo verificar el perfil de administrador con el servidor.");
    } finally {
      if (activeCtrl === ctrl) activeCtrl = null;
    }
  }

  async function handleSignOut() {
    resetAllState();
    currentUser = null;
    currentUid = null;
    if (forbiddenBox) forbiddenBox.hidden = true;
    if (authRequiredBox) authRequiredBox.hidden = false;
    setError("");
    setStatus("");
    try {
      if (authMod && authInstance) {
        await authMod.signOut(authInstance);
      }
    } catch {
      setError("Estado local limpiado, pero no se confirmó el cierre con el proveedor.");
    }
  }

  if (signoutBtn) signoutBtn.addEventListener("click", handleSignOut);
  if (signoutForbiddenBtn) signoutForbiddenBtn.addEventListener("click", handleSignOut);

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
            resetAllState();
            if (forbiddenBox) forbiddenBox.hidden = true;
            if (authRequiredBox) authRequiredBox.hidden = false;
            setStatus("");
            return;
          }
          verifyAdminSession(user);
        });
      } catch {
        resetAllState();
        setStatus("");
        setError("No se pudo inicializar el proveedor de identidad.");
      }
    })();
  }
}
