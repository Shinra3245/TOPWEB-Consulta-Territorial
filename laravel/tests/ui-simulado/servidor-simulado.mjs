// Arnés de UI SIMULADO (no producción): Blade/CSS/JS reales servidos por
// `php artisan serve`, con Firebase Auth y /api/v1 sustituidos por dobles.
// Uso: php artisan serve --port=8010 & node tests/ui-simulado/servidor-simulado.mjs
// Abrir http://127.0.0.1:8011/consulta?rol=consulta (o rol=administrador, rol=ninguno).
// Datos: CSV públicos del repo (docs/semana-1). Sin cuentas, correos ni tokens reales.
import http from "node:http";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");
const ORIGEN = process.env.LARAVEL_ORIGEN || "http://127.0.0.1:8010";
const PUERTO = Number(process.env.PUERTO || 8011);
const RETRASO_API_MS = Math.max(0, Number(process.env.CT_SIMULATED_API_DELAY_MS || 0));
const solicitudesSimuladas = [];

const csv = (f) => {
  const [cab, ...filas] = readFileSync(path.join(RAIZ, "docs/semana-1", f), "utf8").trim().split(/\r?\n/);
  const k = cab.split(",");
  return filas.map((l) => Object.fromEntries(l.split(",").map((v, i) => [k[i], v])));
};
const coords = csv("coordenadas-20-localidades.csv");
const obs = csv("catalogo-20-localidades.csv");
const UNIVERSO = "Total de personas o viviendas según definición ITER 2020; texto largo deliberado para probar el ajuste de columnas en la tabla de detalle sin desbordar el panel lateral.";
const localidades = coords.map((c, i) => ({
  clave_oficial: c.clave_localidad,
  // Una localidad con marcado HTML para comprobar que se pinta como texto.
  nombre: i === 19 ? `${c.nombre_localidad} <img src=x onerror=alert(1)>` : c.nombre_localidad,
  municipio: "Celaya",
  latitud: Number(c.latitud),
  longitud: Number(c.longitud),
}));
const fuentes = [{ codigo: "INEGI_CENSO_2020", institucion: "INEGI (simulado)", titulo: "ITER 2020", edicion: "fixture local", fecha_consulta: "2026-12-04" }];
const obsDe = (cv) => obs.filter((o) => o.clave_localidad === cv).map((o) => ({
  indicador: o.indicador, unidad: o.unidad, universo: UNIVERSO, periodo: Number(o.periodo),
  valor: o.valor === "" ? null : Number(o.valor), estado: o.estado, fuente: o.fuente, nota: null,
}));

const MOD_APP = `export const getApps=()=>[];export const getApp=()=>({});export const initializeApp=(c)=>({c});`;
const MOD_AUTH = `
const rolUrl=new URLSearchParams(location.search).get("rol");
if(rolUrl) sessionStorage.setItem("sim-rol", rolUrl);
const rol=sessionStorage.getItem("sim-rol")||"consulta";
const user= rol==="ninguno"?null:{uid:"sim-"+rol,email:null,emailVerified:true,getIdToken:async()=>"sim-"+rol};
const subs=new Set(); let actual=user;
export const browserSessionPersistence={}, inMemoryPersistence={};
export const initializeAuth=()=>({}); export const getAuth=()=>({}); export const setPersistence=async()=>{};
export const onAuthStateChanged=(a,cb)=>{subs.add(cb);setTimeout(()=>cb(actual),50);return()=>subs.delete(cb);};
export const signOut=async()=>{actual=null;sessionStorage.setItem("sim-rol","ninguno");subs.forEach(cb=>cb(null));};
const no=async()=>{throw Object.assign(new Error("simulado"),{code:"auth/operation-not-allowed"});};
export const signInWithEmailAndPassword=no, createUserWithEmailAndPassword=no, sendEmailVerification=no, sendPasswordResetEmail=no;`;

function api(req, res, url) {
  const rol = (req.headers.authorization || "").replace("Bearer sim-", "");
  const j = (s, b) => { res.writeHead(s, { "content-type": "application/json" }); res.end(JSON.stringify(b)); };
  if (!["consulta", "administrador"].includes(rol)) return j(401, { message: "Sin sesión (simulado)" });
  if (req.method !== "GET") return j(403, { message: "Arnés simulado: escrituras deshabilitadas" });
  const p = url.pathname.replace("/api/v1", "");
  if (p === "/perfil") return j(200, { nombre: `Usuario simulado (${rol})`, correo: null, rol });
  if (p === "/localidades") {
    const q = (url.searchParams.get("q") || "").toLowerCase();
    return j(200, { localidades: localidades.filter((l) => !q || l.nombre.toLowerCase().includes(q) || l.clave_oficial.includes(q)) });
  }
  let m = p.match(/^\/localidades\/(\d{9})$/);
  if (m) { const l = localidades.find((x) => x.clave_oficial === m[1]); return l ? j(200, { localidad: l, periodo: 2020, observaciones: obsDe(m[1]), fuentes }) : j(404, { message: "No encontrada" }); }
  if (p === "/comparaciones") {
    const a = localidades.find((x) => x.clave_oficial === url.searchParams.get("localidad_a"));
    const b = localidades.find((x) => x.clave_oficial === url.searchParams.get("localidad_b"));
    if (!a || !b) return j(422, { message: "Parámetros inválidos" });
    const oa = obsDe(a.clave_oficial), ob = obsDe(b.clave_oficial);
    return j(200, { localidad_a: a, localidad_b: b, periodo: 2020, fuentes, indicadores: oa.map((o) => ({
      indicador: { clave: o.indicador, unidad: o.unidad, universo: UNIVERSO }, a: o, b: ob.find((x) => x.indicador === o.indicador) || null })) });
  }
  if (/^\/fichas\/localidades\/\d{9}\/pdf$/.test(p) || p === "/fichas/comparacion/pdf") {
    res.writeHead(200, { "content-type": "application/pdf" });
    return res.end(Buffer.from("%PDF-1.4\n% Simulación de PDF\n%%EOF\n"));
  }
  if (p === "/indicadores") return j(200, { indicadores: [...new Set(obs.map((o) => o.indicador))].map((c) => ({ clave: c, nombre: c, unidad: "persona", universo: UNIVERSO })) });
  if (p === "/fuentes") return j(200, { fuentes });
  return j(404, { message: "Ruta no simulada" });
}

http.createServer((req, res) => {
  const url = new URL(req.url, "http://x");
  if (url.pathname === "/__sim/requests" && req.method === "GET") {
    const solicitudes = solicitudesSimuladas.splice(0);
    res.writeHead(200, { "content-type": "application/json" });
    return res.end(JSON.stringify(solicitudes));
  }
  if (url.pathname === "/__sim/firebase-app.js" || url.pathname === "/__sim/firebase-auth.js") {
    res.writeHead(200, { "content-type": "text/javascript" });
    return res.end(url.pathname.endsWith("app.js") ? MOD_APP : MOD_AUTH);
  }
  if (url.pathname.startsWith("/api/v1/")) {
    const registro = { path: url.pathname, query: url.search, aborted: false };
    solicitudesSimuladas.push(registro);
    req.on("aborted", () => { registro.aborted = true; });
    res.on("close", () => {
      if (!res.writableEnded) registro.aborted = true;
    });
    const puedeRetrasarse = /^\/api\/v1\/localidades\/\d{9}$/.test(url.pathname)
      || url.pathname === "/api/v1/comparaciones"
      || url.pathname.startsWith("/api/v1/fichas/");
    if (puedeRetrasarse && RETRASO_API_MS > 0) {
      return setTimeout(() => {
        if (!res.destroyed) api(req, res, url);
      }, RETRASO_API_MS);
    }
    return api(req, res, url);
  }
  const up = http.request(ORIGEN + req.url, { method: req.method, headers: { ...req.headers } }, (r) => {
    const chunks = []; r.on("data", (c) => chunks.push(c)); r.on("end", () => {
      let body = Buffer.concat(chunks); const h = { ...r.headers };
      delete h["content-length"];
      if (url.pathname === "/js/firebase-sesion.js") body = Buffer.from(body.toString().replace(/https:\/\/www\.gstatic\.com\/firebasejs\/[\d.]+\/(firebase-(app|auth))\.js/g, "/__sim/$1.js"));
      if ((h["content-type"] || "").includes("text/html")) body = Buffer.from(body.toString().replace(/(<body[^>]*>)/, '$1<p style="position:fixed;bottom:8px;left:8px;z-index:9999;background:#7a1f00;color:#fff;padding:4px 8px;font:12px sans-serif;border-radius:4px">ENTORNO SIMULADO · Firebase y API falsos</p>'));
      res.writeHead(r.statusCode, h); res.end(body);
    });
  });
  req.pipe(up);
}).listen(PUERTO, "127.0.0.1", () => console.log(`Arnés simulado en http://127.0.0.1:${PUERTO}`));
