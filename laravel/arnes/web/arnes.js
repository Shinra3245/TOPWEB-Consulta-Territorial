// Arnés local: inicia sesión con Firebase real y consulta la API Laravel real del mismo origen.
// Reglas: el token solo vive en una variable local de esta función; nunca se imprime, registra,
// guarda (persistencia en memoria) ni se pone en la URL. La contraseña tampoco.
const VERSION_SDK = '12.1.0'; // misma versión que public/js/acceso.js
const $ = (id) => document.getElementById(id);
const estado = (t, error = false) => { $('estado').textContent = t; $('estado').className = error ? 'error' : ''; };

// Si llegó algo por la URL (p. ej. alguien envió el formulario sin JS), se limpia sin leerlo.
if (location.search || location.hash) history.replaceState(null, '', location.pathname);

const cfg = window.ARNES_FIREBASE;
const valido = cfg && /^[A-Za-z0-9_-]{20,64}$/.test(cfg.apiKey) && /^[a-z0-9-]{4,40}$/.test(cfg.projectId)
  && /^[a-z0-9.-]{4,253}$/.test(cfg.authDomain);
let sdk = null;
if (!valido) {
  estado('Configuración de Firebase ausente o inválida: el arnés no se habilita.', true);
} else {
  try {
    const [app, auth] = await Promise.all([
      import(`https://www.gstatic.com/firebasejs/${VERSION_SDK}/firebase-app.js`),
      import(`https://www.gstatic.com/firebasejs/${VERSION_SDK}/firebase-auth.js`),
    ]);
    const instancia = auth.getAuth(app.initializeApp(cfg, 'arnes'));
    await auth.setPersistence(instancia, auth.inMemoryPersistence);
    sdk = { auth, instancia };
    $('campos').disabled = false;
    estado('Listo. Introduzca la cuenta de prueba.');
  } catch {
    estado('No se pudo cargar el SDK de Firebase: el arnés queda deshabilitado (falla cerrado).', true);
  }
}

const pruebas = [
  { nombre: 'GET /api/v1/perfil', metodo: 'GET', ruta: '/api/v1/perfil', esperado: 200, revisar: (j) => j && j.rol === 'consulta' ? null : 'rol distinto de consulta' },
  { nombre: 'GET /api/v1/localidades', metodo: 'GET', ruta: '/api/v1/localidades', esperado: 200, revisar: (j) => j?.localidades?.length === 20 ? null : 'no son 20 localidades' },
  { nombre: 'GET /api/v1/indicadores', metodo: 'GET', ruta: '/api/v1/indicadores', esperado: 200 },
  { nombre: 'GET /api/v1/fuentes', metodo: 'GET', ruta: '/api/v1/fuentes', esperado: 200 },
  { nombre: 'GET /api/v1/localidades/110070001?periodo=2020', metodo: 'GET', ruta: '/api/v1/localidades/110070001?periodo=2020', esperado: 200 },
  { nombre: 'GET /api/v1/comparaciones', metodo: 'GET', ruta: '/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070102&periodo=2020', esperado: 200 },
  { nombre: 'GET ficha PDF', metodo: 'GET', ruta: '/api/v1/fichas/localidades/110070001/pdf?periodo=2020', esperado: 200, binario: true },
  { nombre: 'POST /api/v1/admin/fuentes (rol consulta)', metodo: 'POST', ruta: '/api/v1/admin/fuentes', esperado: 403,
    cuerpo: { codigo: 'ARNES_NO_DEBE_EXISTIR', institucion: 'Arnés', titulo: 'No debe guardarse', fecha_consulta: '2024-01-01' } },
  { nombre: 'Sin escritura tras el 403', metodo: 'GET', ruta: '/api/v1/fuentes', esperado: 200,
    revisar: (j) => !Array.isArray(j?.fuentes) ? 'respuesta inválida' : j.fuentes.some((f) => f.codigo === 'ARNES_NO_DEBE_EXISTIR') ? 'la fuente se guardó' : null },
  { nombre: 'GET /api/v1/perfil sin token', metodo: 'GET', ruta: '/api/v1/perfil', esperado: 401, sinToken: true },
];

$('formulario').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  if (!sdk) return;
  const correo = $('correo').value;
  const clave = $('clave').value;
  $('clave').value = '';
  $('campos').disabled = true;
  const cuerpoTabla = $('resultados').querySelector('tbody');
  cuerpoTabla.replaceChildren();
  $('resumen').textContent = '';
  let fallas = 0;
  try {
    estado('Iniciando sesión con Firebase…');
    const cred = await sdk.auth.signInWithEmailAndPassword(sdk.instancia, correo, clave);
    const token = await cred.user.getIdToken(true);
    estado('Sesión iniciada. Ejecutando pruebas contra Laravel…');
    $('resultados').hidden = false;
    for (const p of pruebas) {
      let obtenido = 'error de red';
      let detalle = null;
      try {
        const h = { Accept: p.binario ? 'application/pdf' : 'application/json' };
        if (!p.sinToken) h.Authorization = `Bearer ${token}`;
        if (p.cuerpo) h['Content-Type'] = 'application/json';
        const r = await fetch(p.ruta, { method: p.metodo, headers: h, body: p.cuerpo ? JSON.stringify(p.cuerpo) : undefined,
          cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' });
        obtenido = r.status;
        if (p.binario) {
          const b = new Uint8Array(await r.arrayBuffer());
          if (r.status === 200 && String.fromCharCode(...b.slice(0, 5)) !== '%PDF-') detalle = 'no es PDF';
        } else {
          const j = await r.json().catch(() => null);
          if (r.status === p.esperado && p.revisar) detalle = p.revisar(j);
          if (r.status !== p.esperado && j?.error) detalle = `código ${j.error}`;
        }
      } catch { /* se informa como error de red */ }
      const ok = obtenido === p.esperado && !detalle;
      if (!ok) fallas++;
      const fila = document.createElement('tr');
      for (const t of [p.nombre, String(p.esperado), String(obtenido) + (detalle ? ` (${detalle})` : ''), ok ? 'OK' : 'FALLA']) {
        const td = document.createElement('td'); td.textContent = t; fila.append(td);
      }
      fila.lastChild.className = ok ? 'ok' : 'falla';
      cuerpoTabla.append(fila);
    }
    $('resumen').textContent = fallas === 0 ? `Todas las pruebas (${pruebas.length}) pasaron.` : `${fallas} de ${pruebas.length} pruebas fallaron.`;
    estado('Pruebas terminadas. Sesión cerrada.');
  } catch {
    estado('No se pudo iniciar sesión. No se ejecutaron pruebas.', true);
  } finally {
    await sdk.auth.signOut(sdk.instancia).catch(() => {});
    $('campos').disabled = false;
  }
});
