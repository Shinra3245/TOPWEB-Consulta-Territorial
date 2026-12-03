import { crearSesionFirebase } from "../../frontend/src/services/sesionFirebase.mjs";
// SDK SIMULADO (arnés de inspección): no contacta Firebase; tokens de prueba firmados localmente.
const TA = __TA__, TC = __TC__;
const q = new URLSearchParams(location.search);
const quien = q.get("u") ?? "a";
const TOKEN = quien === "c" ? TC : TA;
const mk = (q2) => ({ uid: "u-" + q2, email: q2 + "@example.com", getIdToken: async () => (q2 === "c" ? TC : TA) });
let usuario = mk(quien); const oyentes = new Set();
const emitir = () => oyentes.forEach((f) => f(usuario));
const sdk = { getApps: () => [], getApp: () => ({}), initializeApp: () => ({}), getAuth: () => ({}),
  browserSessionPersistence: "s", setPersistence: async () => {},
  onAuthStateChanged: (_a, f) => { oyentes.add(f); f(q.get("anon") ? null : usuario); return () => oyentes.delete(f); },
  signInWithEmailAndPassword: async (_a, correo) => { usuario = mk(correo.startsWith("admin") ? "a" : "c"); emitir(); return { user: usuario }; },
  signOut: async () => { usuario = null; emitir(); } };
export const sesionFirebase = crearSesionFirebase({ config: { apiKey: "sim", authDomain: "sim", projectId: "sim", appId: "sim" }, sdk });

const esc = q.get("escenario");
const consola = []; const ce = console.error; console.error = (...a) => { consola.push(a.map(String).join(" ").slice(0, 160)); ce(...a); };
window.addEventListener("error", (e) => consola.push("window.error: " + e.message));
window.addEventListener("unhandledrejection", (e) => consola.push("unhandledrejection: " + String(e.reason).slice(0, 120)));
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
const poner = (id, v) => { const el = document.getElementById(id); if (!el) throw new Error("sin elemento " + id); const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : el.tagName === "SELECT" ? HTMLSelectElement.prototype : HTMLInputElement.prototype; Object.getOwnPropertyDescriptor(proto, "value").set.call(el, v); el.dispatchEvent(new Event(el.tagName === "SELECT" ? "change" : "input", { bubbles: true })); };
const boton = (t) => [...document.querySelectorAll("button")].find((b) => b.textContent.includes(t));
const salida = {};
const publicar = () => { let pre = document.getElementById("harness"); if (!pre) { pre = document.createElement("pre"); pre.id = "harness"; document.body.append(pre); } pre.textContent = JSON.stringify(salida); };
(async () => {
  if (!esc) return;
  if (esc === "recorrido") { await recorrido(); return; }
  if (esc === "dom") { await auditarDom(); return; }
  for (let i = 0; i < 100 && !document.getElementById("obs-localidad"); i++) await esperar(100);
  if (!document.getElementById("obs-localidad")) { salida.sin_formulario = true; return publicar(); }
  if (esc.startsWith("cat_")) { try {
    const bc = (t) => [...document.querySelectorAll(".admin-catalogos button")].find((b) => b.textContent.includes(t));
    const pestana = (t) => bc(t).click();
    const llenar = (tipo, valores) => Object.entries(valores).forEach(([k, v]) => { try { poner(`cat-${tipo}-${k}`, v); } catch (e) { (salida.fallos ??= []).push(k + ": " + e.message + " " + document.getElementById(`cat-${tipo}-${k}`)?.tagName); } });
    if (esc === "cat_ind") { pestana("Indicadores"); await esperar(300); llenar("indicadores", { clave: "IND_UI", descripcion: "Desde la UI", unidad: "persona", universo: "Universo UI" }); await esperar(200); bc("Crear indicador").click(); }
    if (esc === "cat_fuente_js") { pestana("Fuentes"); await esperar(300); llenar("fuentes", { codigo: "F_UI", institucion: "Inst", titulo: "T", enlace: "javascript:alert(1)", fecha_consulta: "2026-01-02" }); await esperar(200); bc("Crear fuente").click(); await esperar(1500); salida.enlaces_peligrosos = document.querySelectorAll('a[href^="javascript"]').length; }
    if (esc === "cat_fuente_futura") { pestana("Fuentes"); await esperar(300); llenar("fuentes", { codigo: "F_FUT", institucion: "Inst", titulo: "T", fecha_consulta: "2999-01-01" }); await esperar(200); bc("Crear fuente").click(); }
    if (esc === "cat_loc_mal") { llenar("localidades", { clave_oficial: "12", nombre: "", municipio: "Celaya", latitud: "95", longitud: "" }); await esperar(200); bc("Crear localidad").click(); }
    if (esc === "cat_borrar") { await esperar(800); bc("Eliminar…").click(); await esperar(200); bc("Confirmar eliminación").click(); }
    if (esc === "cat_borrar_cancela") { await esperar(800); bc("Eliminar…").click(); await esperar(200); salida.pidio_confirmacion = Boolean(bc("Confirmar eliminación")); bc("Cancelar").click(); await esperar(200); salida.sigue_confirmando = Boolean(bc("Confirmar eliminación")); }
    await esperar(2000);
    const cat = document.querySelector(".admin-catalogos");
    salida.cat_alertas = [...cat.querySelectorAll('[role="alert"]')].map((e) => e.textContent.trim().slice(0, 260));
    salida.cat_estados = [...cat.querySelectorAll('.admin-ok')].map((e) => e.textContent.trim().slice(0, 200));
    salida.cat_errores_campo = [...cat.querySelectorAll(".campo-error")].map((e) => e.id + ": " + e.textContent);
    salida.cat_filas = [...cat.querySelectorAll("tbody tr")].map((r) => r.textContent.trim().slice(0, 60)).length;
    } catch (e) { salida.excepcion = String(e); }
    publicar(); return;
  }
  if (esc.startsWith("crear")) {
    poner("obs-localidad", "110070001"); poner("obs-indicador", esc === "crear_mal" ? "POBTOT" : "POBTOT"); poner("obs-periodo", esc === "crear_mal" ? "1800" : "2020"); poner("obs-valor", esc === "crear_mal" ? "1.5" : "5"); poner("obs-fuente", "INEGI_CENSO_2020");
    await esperar(200); boton("Crear observación").click();
  }
  if (esc === "csv") {
    const f = new File(["clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente\n110070001,X,POBTOT,2020,persona,abc,DISPONIBLE,INEGI_CENSO_2020\n110070001,X,POBTOT,2020,persona,,DISPONIBLE,INEGI_CENSO_2020\n"], "malo.csv", { type: "text/csv" });
    const inp = document.getElementById("csv-archivo"); const dt = new DataTransfer(); dt.items.add(f); inp.files = dt.files; inp.dispatchEvent(new Event("change", { bubbles: true }));
    await esperar(200); boton("Validar e importar").click();
  }
  await esperar(2500);
  salida.alertas = [...document.querySelectorAll('[role="alert"]')].map((e) => e.textContent.trim().slice(0, 220));
  salida.estados = [...document.querySelectorAll('[role="status"]')].map((e) => e.textContent.trim().slice(0, 220));
  salida.errores_campo = [...document.querySelectorAll(".campo-error")].map((e) => e.id + ": " + e.textContent);
  salida.filas_tabla = [...document.querySelectorAll("table tbody tr")].map((r) => r.textContent.trim().slice(0, 120));
  publicar();
})();

const tec = (el, v) => { const proto = Object.getPrototypeOf(el); Object.getOwnPropertyDescriptor(proto, "value").set.call(el, v); el.dispatchEvent(new Event("input", { bubbles: true })); };
const texto = () => document.body.innerText;
const ir = async (h, ms = 1500) => { location.hash = h; await esperar(ms); };
async function recorrido() {
  const paso = {}; salida.pasos = paso;
  const hayDatos = () => /Cacalote|Celaya ·|clave 11007/.test(texto());
  await esperar(800);
  await ir("#/catalogo");
  paso.anon_catalogo = { aviso: /exige una sesi/i.test(texto()), items: document.querySelectorAll(".locality-list li").length };
  await ir("#/admin");
  paso.anon_admin = { formularios: Boolean(document.getElementById("obs-localidad")), aviso: /Inicia sesi/.test(texto()) };
  await ir("#/acceso");
  tec(document.getElementById("access-email"), q.get("correo") ?? "admin@example.com"); tec(document.getElementById("access-password"), crypto.randomUUID());
  [...document.querySelectorAll("button")].find((b) => /Iniciar sesi|Entrar|Ingresar/i.test(b.textContent))?.click();
  await esperar(1500);
  paso.login = { visible: /Cerrar sesi/.test(texto()) };
  await ir("#/catalogo", 2500);
  const items = document.querySelectorAll(".locality-list li");
  paso.catalogo = { items: items.length };
  items[0]?.querySelector("button")?.click(); await esperar(2500);
  paso.ficha = { filas: document.querySelectorAll("table tbody tr").length, tieneCero: /\b0\b/.test(document.querySelector("table")?.innerText ?? ""), unidad: /persona|vivienda/i.test(texto()), fuente: /INEGI_CENSO_2020/.test(texto()) };
  const enlaceA = [...document.querySelectorAll("a")].find((a) => /localidad A/.test(a.textContent)); enlaceA?.click(); await esperar(1500);
  await ir(location.hash + "&b=" + (document.querySelectorAll("select option")[3]?.value ?? ""), 3000);
  paso.comparar = { url: location.hash.slice(0, 60), tablas: document.querySelectorAll("table").length, ganador: (texto().match(/.{30}(gana|ganador|mejor).{30}/i) ?? [null])[0], porcentaje: /%/.test(document.querySelector("main")?.innerText ?? "") };
  await ir("#/mapa", 3000);
  paso.mapa = { svgOCanvas: document.querySelectorAll("svg, canvas, .leaflet-container").length > 0 };
  await ir("#/admin", 2500);
  paso.admin = { formularios: Boolean(document.getElementById("obs-localidad")), catalogos: Boolean(document.querySelector(".admin-catalogos")), opciones_localidad: document.querySelectorAll("#obs-localidad option").length };
  const desborde = document.documentElement.scrollWidth > window.innerWidth + 1; paso.admin.desborde_horizontal = desborde;
  await ir("#/acceso", 800);
  [...document.querySelectorAll("button")].find((b) => /Cerrar sesi/.test(b.textContent))?.click(); await esperar(1500);
  paso.logout = { sin_formularios_admin: !document.getElementById("obs-localidad") };
  await ir("#/admin", 1200); paso.tras_logout_admin = { formularios: Boolean(document.getElementById("obs-localidad")), aviso: /Inicia sesi/.test(texto()) };
  await ir("#/catalogo", 1500); paso.tras_logout_catalogo = { items: document.querySelectorAll(".locality-list li").length, datos_visibles: hayDatos(), coincidencia: (texto().match(/.{20}(Cacalote|Celaya ·|clave 11007).{20}/) ?? [null])[0], main_texto: document.querySelector("main")?.innerText.slice(0, 160) };
  await ir("#/comparar?a=110070001&b=110070002", 1500); paso.tras_logout_comparar = { tablas: document.querySelectorAll("table").length };
  const guardado = JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }); paso.almacenamiento_con_token = /eyJ/.test(guardado);
  salida.consola = consola.slice(0, 10);
  publicar();
}

function lintDom() {
  const r = { ids_duplicados: [], sin_nombre: [], describedby_roto: [], enlaces_vacios: 0, desborde: document.documentElement.scrollWidth > window.innerWidth + 1, h1: document.querySelectorAll("h1").length, lang: document.documentElement.lang, imgs_sin_alt: 0, objetivos_pequenos: 0 };
  const vistos = {}; document.querySelectorAll("[id]").forEach((e) => { vistos[e.id] = (vistos[e.id] ?? 0) + 1; });
  r.ids_duplicados = Object.keys(vistos).filter((k) => vistos[k] > 1);
  const nombre = (el) => (el.getAttribute("aria-label") || el.getAttribute("aria-labelledby") && document.getElementById(el.getAttribute("aria-labelledby"))?.textContent || el.labels?.[0]?.textContent || el.textContent || el.getAttribute("title") || "").trim();
  document.querySelectorAll("input:not([type=hidden]), select, textarea, button").forEach((el) => { if (!nombre(el)) r.sin_nombre.push(el.tagName + "#" + (el.id || "?") + "." + el.className.toString().slice(0, 30)); });
  document.querySelectorAll("[aria-describedby]").forEach((el) => el.getAttribute("aria-describedby").split(" ").forEach((i) => { if (!document.getElementById(i)) r.describedby_roto.push(el.id + "->" + i); }));
  document.querySelectorAll("a").forEach((a) => { if (!(a.textContent.trim() || a.getAttribute("aria-label"))) r.enlaces_vacios++; });
  document.querySelectorAll("img").forEach((i) => { if (!i.hasAttribute("alt")) r.imgs_sin_alt++; });
  document.querySelectorAll("button, a.button, input, select").forEach((e) => { const b = e.getBoundingClientRect(); if (b.width && b.height && (b.height < 24 || b.width < 24)) r.objetivos_pequenos++; });
  document.querySelectorAll("[target=_blank]").forEach((a) => { if (!/noopener|noreferrer/.test(a.rel)) (r.blank_sin_rel ??= []).push(a.href.slice(0, 60)); });
  return r;
}
async function auditarDom() {
  salida.rutas = {};
  await esperar(800);
  for (const h of ["#/", "#/catalogo", "#/mapa", "#/comparar?a=110070001&b=110070109", "#/admin", "#/acceso"]) {
    await ir(h, 2500);
    if (h === "#/admin") { [...document.querySelectorAll(".admin-pestanas button")].forEach(() => {}); }
    salida.rutas[h] = lintDom();
    if (h === "#/admin") { for (const t of ["Indicadores", "Fuentes"]) { [...document.querySelectorAll(".admin-catalogos button")].find((b) => b.textContent.includes(t))?.click(); await esperar(600); salida.rutas["#/admin:" + t] = lintDom(); } }
  }
  salida.consola = consola.slice(0, 10);
  publicar();
}
