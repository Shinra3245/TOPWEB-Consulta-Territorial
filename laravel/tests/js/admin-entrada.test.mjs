import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import http from 'node:http';

const cargar = async (archivo) => {
  const codigo = await readFile(new URL(`../../public/js/${archivo}`, import.meta.url), 'utf8');
  return import(`data:text/javascript;base64,${Buffer.from(codigo).toString('base64')}`);
};
const E = await cargar('admin-entrada.js');

test('enteroExacto conserva enteros mayores que 2^53 sin redondeo y rechaza lo no representable', () => {
  for (const t of ['0', '378143', '9007199254740993', '9223372036854775807', ' 0042 ']) {
    assert.equal(E.enteroExacto(t).valor, BigInt(t.trim()));
  }
  assert.equal(E.enteroExacto('9007199254740993').valor.toString(), '9007199254740993');
  for (const t of ['', '-1', '1.5', '1,000', '1e3', '9223372036854775808', '0x10', 'abc', ' ']) {
    assert.ok(E.enteroExacto(t).error, t);
  }
});

test('patchLocalidad omite coordenadas vacías (no las borra) y solo borra con confirmación explícita', () => {
  assert.deepEqual(E.patchLocalidad({ nombre: ' Nuevo ', latRaw: '', lonRaw: '' }), { body: { nombre: 'Nuevo' } });
  assert.deepEqual(E.patchLocalidad({ latRaw: '20.5', lonRaw: '-100.8' }), { body: { latitud: 20.5, longitud: -100.8 } });
  assert.deepEqual(E.patchLocalidad({ borrarCoordenadas: true }), { body: { latitud: null, longitud: null } });
  assert.ok(E.patchLocalidad({ latRaw: '1', lonRaw: '2', borrarCoordenadas: true }).error);
  assert.ok(E.patchLocalidad({}).error, 'sin campos');
  assert.ok(E.patchLocalidad({ latRaw: '20' }).error, 'par incompleto');
  assert.ok(E.patchLocalidad({ latRaw: 'Infinity', lonRaw: '1' }).error);
  assert.ok(E.patchLocalidad({ latRaw: '91', lonRaw: '0' }).error);
  assert.ok(E.patchLocalidad({ latRaw: '0', lonRaw: '-181' }).error);
  assert.deepEqual(E.patchLocalidad({ latRaw: '0', lonRaw: '0' }), { body: { latitud: 0, longitud: 0 } });
});

test('validarCoordenadas: alta admite par vacío y rechaza texto o no finitos', () => {
  assert.deepEqual(E.validarCoordenadas('', ''), { vacias: true });
  for (const [a, b] of [['abc', '1'], ['NaN', '1'], ['1', ''], ['', '1'], ['1e999', '1']]) {
    assert.ok(E.validarCoordenadas(a, b).error, `${a},${b}`);
  }
});

test('CLAVE_RE y enlaceSeguro: sin "/" ni esquemas peligrosos', () => {
  for (const ok of ['POBTOT', 'INEGI_ITER_2020_GUANAJUATO', 'INEGI-ITER-2020', 'a.b']) assert.ok(E.CLAVE_RE.test(ok), ok);
  for (const no of ['A/B', 'A B', 'A%2F', 'A?b', 'A#b', '', 'x'.repeat(51), 'Ñ']) assert.ok(!E.CLAVE_RE.test(no), no);
  assert.deepEqual(E.enlaceSeguro(''), { valor: null });
  assert.equal(E.enlaceSeguro('https://www.inegi.org.mx/x?y=1').valor, 'https://www.inegi.org.mx/x?y=1');
  for (const no of ['javascript:alert(1)', 'JavaScript:alert(1)', 'data:text/html,x', 'no es una url', '//sin-esquema', 'ftp://x']) {
    assert.ok(E.enlaceSeguro(no).error, no);
  }
});

test('ida y vuelta UI→HTTP: el cuerpo enviado lleva el literal exacto y la respuesta se lee como BigInt', async () => {
  let crudo = '';
  const srv = http.createServer((req, res) => {
    let b = '';
    req.on('data', (c) => { b += c; });
    req.on('end', () => {
      crudo = b;
      res.writeHead(201, { 'Content-Type': 'application/json' });
      res.end('{"valor":9007199254740993,"chico":5,"periodo":2020}');
    });
  });
  const puerto = await new Promise((r) => srv.listen(0, '127.0.0.1', () => r(srv.address().port)));
  try {
    globalThis.window = { location: { origin: `http://127.0.0.1:${puerto}` } };
    const S = await cargar('firebase-sesion.js');
    const usuario = { getIdToken: async () => 'sintetico' };
    const valor = E.enteroExacto('9007199254740993').valor;
    const r = await S.apiRequestJson('/api/v1/admin/observaciones', usuario, { method: 'POST', body: { valor, nota: '@@BIG_x_0@@', nulo: null } });
    assert.match(crudo, /"valor":9007199254740993[,}]/);
    assert.match(crudo, /"nota":"@@BIG_x_0@@"/, 'un texto parecido al marcador no se altera');
    assert.equal(r.payload.valor, 9007199254740993n);
    assert.equal(typeof r.payload.chico, 'number');
    assert.equal(r.payload.periodo, 2020);
  } finally {
    srv.close();
    delete globalThis.window;
  }
});

test('formatoEntero muestra exacto un BigInt', () => {
  assert.equal(E.formatoEntero(9007199254740993n).replace(/\D/g, ''), '9007199254740993');
  assert.equal(E.formatoEntero(0).replace(/\D/g, ''), '0');
});
