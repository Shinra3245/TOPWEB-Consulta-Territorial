import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import http from 'node:http';
import { crearWorker } from '../cloudflare/worker.mjs';

const listen = server => new Promise(resolve => server.listen(0, '127.0.0.1', () => resolve(server.address().port)));
const entorno = { RENDER_ORIGIN: 'https://render.example', ORIGIN_SHARED_SECRET: 's'.repeat(40) };

test('Bearer no llega al destino de una redirección para JSON, PDF ni Worker', async () => {
  let recibidos = 0;
  const destino = http.createServer((req, res) => { if (req.headers.authorization || req.headers['x-ct-origin-key']) recibidos++; res.end(); });
  const puertoDestino = await listen(destino);
  let estado = 307;
  const origen = http.createServer((req, res) => { res.writeHead(estado, { Location: `http://127.0.0.1:${puertoDestino}/captura` }); res.end(); });
  const puertoOrigen = await listen(origen);
  const local = `http://127.0.0.1:${puertoOrigen}`;
  try {
    globalThis.window = { location: { origin: local } };
    const codigo = await readFile(new URL('../../laravel/public/js/firebase-sesion.js', import.meta.url), 'utf8');
    const { apiFetchJson, apiFetchPdf } = await import(`data:text/javascript;base64,${Buffer.from(codigo).toString('base64')}`);
    const usuario = { getIdToken: async () => 'sintetico' };
    for (estado of [301, 302, 303, 307, 308]) {
      await assert.rejects(apiFetchJson('/api/v1/localidades', usuario));
      await assert.rejects(apiFetchPdf('/api/v1/fichas/test', usuario));
    }
    await assert.rejects(apiFetchJson(`http://127.0.0.1:${puertoDestino}/api/v1/test`, usuario), /Destino/);
    let solicitud;
    const worker = crearWorker(async req => {
      solicitud = req;
      return fetch(new Request(`${local}${new URL(req.url).pathname}`, { method: req.method, headers: req.headers, redirect: req.redirect }));
    });
    for (estado of [301, 302, 303, 307, 308]) {
      const respuesta = await worker.fetch(new Request('https://worker.example/api/v1/localidades', { headers: { Authorization: 'Bearer sintetico', 'X-CT-Origin-Key': 'forjado', 'X-Forwarded-Host': 'falso.example', Forwarded: 'host=falso.example' } }), entorno);
      assert.equal(respuesta.status, 502);
      assert.equal(respuesta.headers.get('strict-transport-security'), 'max-age=31536000');
    }
    assert.equal(solicitud.redirect, 'manual');
    assert.equal(solicitud.headers.get('x-ct-origin-key'), entorno.ORIGIN_SHARED_SECRET);
    assert.equal(solicitud.headers.get('x-forwarded-host'), null);
    assert.equal(solicitud.headers.get('forwarded'), null);
    assert.equal(new URL(solicitud.url).origin, 'https://render.example');
    assert.equal(recibidos, 0);
    assert.equal((await worker.fetch(new Request('https://worker.example/'), { ...entorno, RENDER_ORIGIN: 'https://user:pass@render.example' })).status, 503);
    assert.equal((await worker.fetch(new Request('https://worker.example/'), { RENDER_ORIGIN: 'https://render.example' })).status, 503);
  } finally {
    origen.close(); destino.close(); delete globalThis.window;
  }
});

test('Worker conserva POST y nunca transforma la ruta en un origen distinto', async () => {
  const worker = crearWorker(async req => {
    assert.equal(new URL(req.url).origin, 'https://render.example');
    assert.equal(new URL(req.url).pathname, '//otro.example/ruta');
    assert.equal(req.method, 'POST');
    assert.equal(req.redirect, 'manual');
    assert.equal(await req.text(), 'contenido');
    return new Response('ok');
  });
  const request = new Request('https://worker.example//otro.example/ruta', { method: 'POST', body: 'contenido' });
  const respuesta = await worker.fetch(request, entorno);
  assert.equal(respuesta.status, 200);
  assert.equal(respuesta.headers.get('strict-transport-security'), 'max-age=31536000');
});
