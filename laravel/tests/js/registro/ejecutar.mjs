// Arnés de navegador del registro con correo verificado (Chrome headless). SDK de Firebase y API SIMULADOS:
// no se contacta Firebase, no se envían correos y no se usa base de datos. La página es el HTML real de Laravel (/acceso).
// Uso: node tests/js/registro/ejecutar.mjs   (requiere php, laravel/vendor y Chrome en $CHROME o google-chrome)
import { spawn, execFile } from "node:child_process";
import { mkdtemp, rm } from "node:fs/promises";
import os from "node:os";
import http from "node:http";
import { readFile } from "node:fs/promises";
import { randomBytes } from "node:crypto";
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const LARAVEL = path.resolve(AQUI, "../../..");
const CHROME = process.env.CHROME || "google-chrome";
const listen = (s) => new Promise((r) => s.listen(0, "127.0.0.1", () => r(s.address().port)));
const libre = async () => { const s = http.createServer(); const p = await listen(s); s.close(); return p; };

const puertoPhp = await libre();
const php = spawn("php", ["-S", `127.0.0.1:${puertoPhp}`, "-t", ".", path.join(LARAVEL, "vendor/laravel/framework/src/Illuminate/Foundation/resources/server.php")], {
  cwd: path.join(LARAVEL, "public"), stdio: "ignore",
  env: { ...process.env, APP_ENV: "local", APP_DEBUG: "false", APP_KEY: "base64:" + randomBytes(32).toString("base64"), SESSION_DRIVER: "array",
    CACHE_STORE: "array", LOG_CHANNEL: "stderr", DB_CONNECTION: "sqlite", DB_DATABASE: ":memory:", DB_URL: "", FIREBASE_REGISTRO_PUBLICO: "true",
    FIREBASE_API_KEY: "clave-publica-simulada", FIREBASE_AUTH_DOMAIN: "simulado.invalid", FIREBASE_PROJECT_ID: "proyecto-simulado", FIREBASE_APP_ID: "1:0:web:simulado" },
});
let html = "";
try {
  for (let i = 0; i < 50 && !html; i++) {
    await new Promise((r) => setTimeout(r, 200));
    html = await fetch(`http://127.0.0.1:${puertoPhp}/acceso`).then((r) => r.text()).catch(() => "");
  }
} finally { php.kill(); }
assert.ok(html.includes("data-registro-publico=\"1\""), "no se obtuvo /acceso de Laravel con registro activo");
html = html.replaceAll(`http://127.0.0.1:${puertoPhp}`, "");

// API simulada: perfil/registro según el token sintético "<escenario>.<verificado>".
const estadoApi = {};
const api = (req, res) => {
  const [esc, verif] = (req.headers.authorization || "").replace(/^Bearer /, "").split(".");
  const st = (estadoApi[esc] ??= { registrado: false, llamadas: [] });
  st.llamadas.push(`${req.method} ${req.url}${req.headers["content-type"] ? " con-cuerpo" : ""}`);
  const json = (c, b) => { res.writeHead(c, { "Content-Type": "application/json" }); res.end(JSON.stringify(b)); };
  if (verif !== "1") return json(403, { error: "EMAIL_NOT_VERIFIED", message: "x" });
  if (esc === "servidor_rechaza") return json(403, { error: "EMAIL_NOT_VERIFIED", message: "x" });
  if (req.url === "/api/v1/registro" && req.method === "POST") {
    if (esc === "registro_409") return json(409, { error: "EMAIL_IN_USE", message: "x" });
    st.registrado = true; return json(201, { uid: "u", nombre: "Nueva", correo: "nueva@example.test", rol: "consulta", creado: true });
  }
  if (req.url === "/api/v1/perfil") return st.registrado ? json(200, { uid: "u", nombre: "Nueva", correo: "nueva@example.test", rol: "consulta" }) : json(403, { error: "FORBIDDEN", message: "x" });
  json(404, { error: "NOT_FOUND" });
};
const servidor = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://x");
  if (url.pathname.startsWith("/api/")) return api(req, res);
  if (url.pathname === "/acceso") { res.writeHead(200, { "Content-Type": "text/html" }); return res.end(html); }
  if (url.pathname.startsWith("/__stub/")) {
    res.writeHead(200, { "Content-Type": "text/javascript" }); return res.end(await readFile(path.join(AQUI, "stub-" + path.basename(url.pathname))));
  }
  try {
    let cuerpo = await readFile(path.join(LARAVEL, "public", path.normalize(url.pathname)));
    const tipo = url.pathname.endsWith(".js") ? "text/javascript" : url.pathname.endsWith(".css") ? "text/css" : "application/octet-stream";
    if (url.pathname === "/js/firebase-sesion.js") cuerpo = cuerpo.toString().replaceAll("https://www.gstatic.com/firebasejs/12.1.0/", "/__stub/");
    res.writeHead(200, { "Content-Type": tipo }); res.end(cuerpo);
  } catch { res.writeHead(404); res.end(); }
});
const puerto = await listen(servidor);
const perfilChrome = await mkdtemp(path.join(os.tmpdir(), "registro-chrome-"));   // perfil desechable: nunca el del usuario
const correr = async (esc) => {
  // Asíncrono: el servidor simulado de este mismo proceso debe seguir respondiendo mientras Chrome carga la página.
  const dom = await new Promise((ok, mal) => execFile(CHROME, ["--headless=new", "--no-sandbox", "--disable-gpu", `--user-data-dir=${perfilChrome}`,
    "--virtual-time-budget=15000", "--window-size=390,900", "--dump-dom", `http://127.0.0.1:${puerto}/acceso?escenario=${esc}`],
    { encoding: "utf8", timeout: 90000, maxBuffer: 1 << 24 }, (e, out) => (e ? mal(e) : ok(out))));
  const m = dom.match(/<pre id="harness">([^<]*)/);
  assert.ok(m, `sin resultado del escenario ${esc}`);
  const r = JSON.parse(m[1].replaceAll("&quot;", '"').replaceAll("&amp;", "&").replaceAll("&lt;", "<").replaceAll("&gt;", ">"));
  r.api_servidor = estadoApi[esc]?.llamadas || [];
  return r;
};
const resultados = {};
let fallos = 0;
const caso = (nombre, fn) => { try { fn(); console.log("ok  ", nombre); } catch (e) { fallos++; console.log("FALLA", nombre, "\n     ", e.message.split("\n")[0]); } };
try {
  for (const esc of ["registro", "registro_409", "no_coinciden", "existente_sin_verificar", "servidor_rechaza", "cerrar"]) resultados[esc] = await correr(esc);
  const r = resultados.registro;
  caso("registro: crea cuenta, solicita verificación y muestra espera sin llamar a la API", () => {
    assert.equal(r.excepcion, undefined);
    assert.ok(r.tras_crear.llamadas.includes("createUser:ok") && r.tras_crear.llamadas.includes("sendEmailVerification"));
    assert.equal(r.tras_crear.verificacion, true); assert.equal(r.tras_crear.formulario, false);
    assert.equal(r.tras_crear.reenviar.deshabilitado, true); assert.match(r.tras_crear.reenviar.texto, /\(\d+ s\)/);
  });
  caso("registro: «Ya verifiqué» sin verificar recarga y sigue esperando", () => {
    assert.ok(r.sin_verificar_aun.llamadas.includes("reload")); assert.equal(r.sin_verificar_aun.verificacion, true);
    assert.match(r.sin_verificar_aun.estado, /Aún no se confirma/);
    assert.ok(!r.sin_verificar_aun.llamadas.includes("getIdToken:forzado"));
  });
  caso("registro: tras verificar fuerza token nuevo, da de alta por POST sin cuerpo y muestra rol de servidor", () => {
    assert.ok(r.tras_verificar.llamadas.includes("getIdToken:forzado"));
    assert.deepEqual(r.api_servidor, ["GET /api/v1/perfil", "POST /api/v1/registro", "GET /api/v1/perfil"]);
    assert.equal(r.tras_verificar.sesion, true); assert.equal(r.tras_verificar.rol, "consulta");
  });
  caso("registro: 409 de correo en uso muestra error sin sesión", () => {
    const x = resultados.registro_409.tras_verificar;
    assert.equal(x.sesion, false); assert.match(x.error, /asociado a otra cuenta/);
  });
  caso("contraseñas distintas: no crea cuenta", () => {
    const x = resultados.no_coinciden;
    assert.ok(!x.final.llamadas.some((l) => l.startsWith("createUser"))); assert.match(x.final.error, /no coinciden/);
  });
  caso("cuenta existente sin verificar: panel de verificación y ninguna petición a la API", () => {
    const x = resultados.existente_sin_verificar;
    assert.equal(x.final.verificacion, true); assert.deepEqual(x.api_servidor, []);
  });
  caso("cliente dice verificado pero el servidor responde EMAIL_NOT_VERIFIED: no se concede acceso", () => {
    const x = resultados.servidor_rechaza;
    assert.equal(x.final.verificacion, true); assert.equal(x.final.sesion, false); assert.ok(x.api_servidor.length >= 1 && x.api_servidor.every((l) => l === "GET /api/v1/perfil"), JSON.stringify(x.api_servidor));
  });
  caso("cerrar sesión desde la espera limpia el estado", () => {
    const x = resultados.cerrar;
    assert.ok(x.final.llamadas.includes("signOut")); assert.equal(x.final.formulario, true); assert.equal(x.final.verificacion, false); assert.equal(x.password_vacio, true);
  });
  caso("sin credenciales en URL ni almacenamiento", () => {
    for (const x of Object.values(resultados)) { assert.equal(x.url, `/acceso?escenario=${x.escenario}`); assert.equal(x.almacenamiento, 0); }
  });
} finally { servidor.close(); await rm(perfilChrome, { recursive: true, force: true }); }
console.log(fallos ? `${fallos} caso(s) fallido(s)` : "todos los casos pasaron");
process.exit(fallos ? 1 : 0);
