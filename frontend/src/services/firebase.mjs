import { getApp, getApps, initializeApp } from "@firebase/app";
import {
  browserSessionPersistence,
  getAuth,
  onAuthStateChanged,
  setPersistence,
  signInWithEmailAndPassword,
  signOut,
} from "@firebase/auth";
import { crearSesionFirebase } from "./sesionFirebase.mjs";

const entorno = import.meta.env ?? {};
const config = {
  apiKey: entorno.VITE_FIREBASE_API_KEY,
  authDomain: entorno.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: entorno.VITE_FIREBASE_PROJECT_ID,
  appId: entorno.VITE_FIREBASE_APP_ID,
};

export const sesionFirebase = crearSesionFirebase({
  config,
  sdk: {
    getApps,
    getApp,
    initializeApp,
    getAuth,
    browserSessionPersistence,
    setPersistence,
    onAuthStateChanged,
    signInWithEmailAndPassword,
    signOut,
  },
});
