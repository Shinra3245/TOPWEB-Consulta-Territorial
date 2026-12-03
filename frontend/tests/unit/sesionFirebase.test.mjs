import test from "node:test";
import assert from "node:assert/strict";
import { crearSesionFirebase, mensajeDeErrorAuth } from "../../src/services/sesionFirebase.mjs";

const CONFIG = {
  apiKey: "web-key",
  authDomain: "consulta.example.firebaseapp.com",
  projectId: "consulta-example",
  appId: "1:1:web:example",
};

function sdkFalso() {
  const llamadas = [];
  const auth = { name: "auth" };
  const app = { name: "app" };
  const sdk = {
    browserSessionPersistence: "session",
    getApps: () => [],
    getApp: () => app,
    initializeApp: (config) => { llamadas.push(["initializeApp", config]); return app; },
    getAuth: (recibida) => { llamadas.push(["getAuth", recibida]); return auth; },
    setPersistence: async (...args) => { llamadas.push(["setPersistence", ...args]); },
    onAuthStateChanged: (...args) => { llamadas.push(["onAuthStateChanged", ...args]); return () => llamadas.push(["unsubscribe"]); },
    signInWithEmailAndPassword: async (...args) => { llamadas.push(["signIn", ...args]); return { user: { uid: "uid-1" } }; },
    signOut: async (...args) => { llamadas.push(["signOut", ...args]); },
  };
  return { sdk, llamadas, auth };
}

test("Firebase sin configuración queda cerrado y no inicializa SDK", async () => {
  const { sdk, llamadas } = sdkFalso();
  const sesion = crearSesionFirebase({ config: {}, sdk });
  assert.equal(sesion.configurada, false);
  await assert.rejects(sesion.iniciarSesion("a@b.test", "secret"), /FIREBASE_NOT_CONFIGURED/);
  await sesion.cerrarSesion();
  assert.deepEqual(llamadas, []);
});

test("rechaza configuración de ejemplo sin llamar a Firebase", () => {
  const { sdk, llamadas } = sdkFalso();
  const sesion = crearSesionFirebase({ config: { ...CONFIG, apiKey: "replace-this" }, sdk });
  assert.equal(sesion.configurada, false);
  assert.deepEqual(llamadas, []);
});

test("usa persistencia de sesión, observa cambios y solo habilita correo/contraseña", async () => {
  const { sdk, llamadas, auth } = sdkFalso();
  const sesion = crearSesionFirebase({ config: CONFIG, sdk });
  await sesion.lista;
  const usuario = await sesion.iniciarSesion("  persona@example.test ", "password");
  const listener = () => {};
  const unsubscribe = sesion.suscribir(listener);
  await sesion.cerrarSesion();

  assert.equal(usuario.uid, "uid-1");
  assert.deepEqual(llamadas.find(([nombre]) => nombre === "setPersistence"), ["setPersistence", auth, "session"]);
  assert.deepEqual(llamadas.find(([nombre]) => nombre === "signIn"), ["signIn", auth, "persona@example.test", "password"]);
  assert.deepEqual(llamadas.find(([nombre]) => nombre === "onAuthStateChanged"), ["onAuthStateChanged", auth, listener]);
  assert.ok(llamadas.some(([nombre]) => nombre === "signOut"));
  unsubscribe();
  assert.ok(llamadas.some(([nombre]) => nombre === "unsubscribe"));
});

test("no expone si una cuenta existe en el mensaje de credenciales inválidas", () => {
  const mensaje = mensajeDeErrorAuth({ code: "auth/user-not-found" });
  assert.match(mensaje, /No se pudo iniciar sesión/);
  assert.doesNotMatch(mensaje, /no existe|user-not-found/i);
});
