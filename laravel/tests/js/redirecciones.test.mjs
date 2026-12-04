import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import http from 'node:http';

const listen = s => new Promise(resolve => s.listen(0, '127.0.0.1', () => resolve(s.address().port)));

test('las cuatro peticiones protegidas rechazan redirecciones y destinos externos', async () => {
  let filtraciones = 0;
  let obtenidos = 0;
  const receptor = http.createServer((req, res) => { if (req.headers.authorization) filtraciones++; res.end(); });
  const puertoReceptor = await listen(receptor);
  let estado = 307;
  const origen = http.createServer((req, res) => { req.resume(); res.writeHead(estado, { Location: `http://127.0.0.1:${puertoReceptor}/captura` }); res.end(); });
  const puertoOrigen = await listen(origen);
  try {
    globalThis.window = { location: { origin: `http://127.0.0.1:${puertoOrigen}` } };
    const codigo = await readFile(new URL('../../public/js/firebase-sesion.js', import.meta.url), 'utf8');
    const mod = await import(`data:text/javascript;base64,${Buffer.from(codigo).toString('base64')}`);
    const usuario = { getIdToken: async () => { obtenidos++; return 'sintetico'; } };
    const llamadas = [
      url => mod.apiFetchJson(url, usuario),
      url => mod.apiFetchPdf(url, usuario),
      url => mod.apiRequestJson(url, usuario, { method: 'POST', body: { prueba: true } }),
      url => mod.apiUploadMultipart(url, usuario, new FormData()),
    ];
    for (estado of [301, 302, 303, 307, 308]) {
      for (const llamar of llamadas) await assert.rejects(llamar('/api/v1/prueba'));
    }
    const antes = obtenidos;
    for (const llamar of llamadas) await assert.rejects(llamar(`http://127.0.0.1:${puertoReceptor}/api/v1/prueba`), /Destino/);
    assert.equal(obtenidos, antes);
    assert.equal(filtraciones, 0);
  } finally {
    receptor.close(); origen.close(); delete globalThis.window;
  }
});
