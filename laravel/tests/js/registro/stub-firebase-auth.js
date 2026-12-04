// SDK Firebase Auth SIMULADO para el arnés de navegador: no contacta Google ni envía correos.
const q = new URLSearchParams(location.search);
const esc = q.get("escenario") || "";
export const llamadas = (window.__llamadas = []);
const anota = (n, extra) => llamadas.push(extra ? `${n}:${extra}` : n);
const estado = (window.__estado = { verificado: esc === "servidor_rechaza", usuario: null, oyentes: [] });
function crearUsuario(email) {
  return {
    uid: "uid-sim-" + esc, email,
    get emailVerified() { return estado.verificadoVisible === true; },
    async reload() { anota("reload"); estado.verificadoVisible = estado.verificado; },
    async getIdToken(forzar) { anota("getIdToken", forzar ? "forzado" : "cache"); return `${esc}.${estado.verificadoVisible ? 1 : 0}`; },
  };
}
const emitir = () => estado.oyentes.forEach((f) => f(estado.usuario));
export const browserSessionPersistence = "session", inMemoryPersistence = "memory";
export function initializeAuth() { const a = { get currentUser() { return estado.usuario; } }; return a; }
export function getAuth() { return initializeAuth(); }
export async function setPersistence(_a, p) { anota("setPersistence", p); }
export function onAuthStateChanged(_a, f) { estado.oyentes.push(f); setTimeout(() => f(estado.usuario), 0); return () => {}; }
export async function createUserWithEmailAndPassword(_a, email, password) {
  anota("createUser", password.length >= 8 ? "ok" : "corta");
  estado.verificadoVisible = false; estado.usuario = crearUsuario(email); setTimeout(emitir, 0); return { user: estado.usuario };
}
export async function signInWithEmailAndPassword(_a, email) {
  anota("signIn"); estado.verificadoVisible = estado.verificado; estado.usuario = crearUsuario(email); setTimeout(emitir, 0); return { user: estado.usuario };
}
export async function sendEmailVerification() { anota("sendEmailVerification"); }
export async function sendPasswordResetEmail() { anota("sendPasswordResetEmail"); }
export async function signOut() { anota("signOut"); estado.usuario = null; emitir(); }
