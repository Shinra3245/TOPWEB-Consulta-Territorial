<!doctype html><html lang="es"><meta charset="utf-8"><meta name="csrf-token" content="{{ csrf_token() }}"><title>Prueba de integración</title>
<h1>Validación local Firebase, Laravel y PostgreSQL</h1><p>La contraseña se envía directamente a Firebase. Esta aplicación es una prueba temporal.</p>
<label>Correo <input id="correo" type="email" autocomplete="username"></label><br><label>Contraseña <input id="clave" type="password" autocomplete="current-password"></label><br><button type="button" id="comprobar" disabled>Comprobar acceso</button><p id="resultado" role="status">Preparando acceso seguro…</p>
<script type="module">
import {initializeApp} from 'https://www.gstatic.com/firebasejs/12.6.0/firebase-app.js';
import {getAuth,signInWithEmailAndPassword,signOut,inMemoryPersistence,setPersistence} from 'https://www.gstatic.com/firebasejs/12.6.0/firebase-auth.js';
const out=document.querySelector('#resultado'), button=document.querySelector('#comprobar'), correo=document.querySelector('#correo'), clave=document.querySelector('#clave');
try {
 const app=initializeApp({apiKey:@json(env('FIREBASE_WEB_API_KEY')),authDomain:'consulta-territorial-topweb.firebaseapp.com',projectId:'consulta-territorial-topweb',appId:'1:428264099864:web:7a8171811197554b0f336d'});
 const auth=getAuth(app); await setPersistence(auth,inMemoryPersistence);
 button.addEventListener('click',async()=>{button.disabled=true;out.textContent='Comprobando…';try {const credential=await signInWithEmailAndPassword(auth,correo.value,clave.value);clave.value='';const token=await credential.user.getIdToken();const r=await fetch('/verificar',{method:'POST',headers:{'Authorization':'Bearer '+token,'X-CSRF-TOKEN':document.querySelector('meta[name=csrf-token]').content,'Accept':'application/json'}});const result=await r.json();out.textContent='Resultado: '+JSON.stringify(result)+' (HTTP '+r.status+')';await signOut(auth);}catch(e){out.textContent='No se completó la comprobación: '+(e.code||'error');}finally{clave.value='';button.disabled=false;}});
 out.textContent='Listo para comprobar.';button.disabled=false;
} catch(e) {out.textContent='No se pudo preparar el acceso; la prueba está desactivada.';}
</script></html>
