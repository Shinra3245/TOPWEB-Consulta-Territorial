// SDK Firebase App SIMULADO + guion del escenario (se carga solo cuando acceso.js inicia el SDK).
export const getApps = () => [], getApp = () => ({}), initializeApp = () => ({});
const q = new URLSearchParams(location.search);
const esc = q.get("escenario");
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
const $ = (s) => document.querySelector(s);
const visible = (s) => { const el = $(s); return Boolean(el && !el.hidden && !el.closest("[hidden]")); };
const poner = (id, v) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event("input", { bubbles: true })); };
const texto = (s) => ($(s)?.textContent || "").trim();
const salida = { escenario: esc };
const foto = (n) => (salida[n] = {
  verificacion: visible("[data-auth-verify]"), sesion: visible("[data-auth-session]"), prohibido: visible("[data-auth-forbidden]"),
  formulario: visible("[data-auth-form]"), estado: texto("[data-auth-status]"), error: texto("[data-auth-error]"),
  rol: texto("[data-profile-rol]"), reenviar: { deshabilitado: $("[data-verify-resend]")?.disabled, texto: texto("[data-verify-resend]") },
  llamadas: [...window.__llamadas], api: [...(window.__api || [])],
});
async function listo() { for (let i = 0; i < 100 && document.getElementById("acceso-email").disabled; i++) await esperar(50); }
async function registrar(clave, confirma) {
  $("[data-toggle-register]").click(); await esperar(50);
  poner("acceso-email", "nueva@example.test"); poner("acceso-password", clave); poner("acceso-password-confirm", confirma);
  $("[data-auth-submit]").click(); await esperar(400);
}
(async () => {
  await esperar(0); await listo();
  try {
    if (esc === "registro" || esc === "registro_409") {
      await registrar("clave-segura-1", "clave-segura-1"); foto("tras_crear");
      $("[data-verify-check]").click(); await esperar(300); foto("sin_verificar_aun");
      window.__estado.verificado = true; $("[data-verify-check]").click(); await esperar(800); foto("tras_verificar");
    } else if (esc === "no_coinciden") {
      await registrar("clave-segura-1", "otra-clave-2"); foto("final");
      salida.confirmacion_limpia = document.getElementById("acceso-password-confirm").value === "";
    } else if (esc === "existente_sin_verificar" || esc === "servidor_rechaza") {
      poner("acceso-email", "viejo@example.test"); poner("acceso-password", "clave-vieja"); $("[data-auth-submit]").click(); await esperar(600); foto("final");
    } else if (esc === "cerrar") {
      await registrar("clave-segura-1", "clave-segura-1"); $("[data-verify-signout]").click(); await esperar(300); foto("final");
      salida.password_vacio = document.getElementById("acceso-password").value === "";
    }
  } catch (e) { salida.excepcion = String(e); }
  salida.url = location.pathname + location.search;
  try { salida.almacenamiento = localStorage.length + sessionStorage.length; } catch { salida.almacenamiento = "n/d"; }
  const pre = document.createElement("pre"); pre.id = "harness"; pre.textContent = JSON.stringify(salida); document.body.append(pre);
})();
