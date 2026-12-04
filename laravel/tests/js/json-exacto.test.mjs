import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import http from 'node:http';

const codigo = await readFile(new URL('../../public/js/firebase-sesion.js', import.meta.url), 'utf8');
let n = 0;
// Cada carga es un módulo nuevo (detección de soporte incluida).
const cargar = () => import(`data:text/javascript;base64,${Buffer.from(`${codigo}\n// ${n++}`).toString('base64')}`);

const MAX = '9223372036854775807';
const MIN = '-9223372036854775808';

const SEGUROS = [
  null, true, false, 0, -0, 1, -1, 1.5, 1e-7, 2e21, 9007199254740991, 'texto', '', 'ñ😀 \u0000"\\/',
  '@@BIG_x_0@@', '"9007199254740993"', [], {}, [1, [2, [3, { a: null }]]],
  { a: 1, b: 'x', c: [true, null], d: { e: 'f' } }, { 'clave "rara"': 1, '': 2, __proto__x: 3 },
];

test('jsonExacto equivale a JSON.stringify sin BigInt (determinista, sin marcadores)', async () => {
  const { jsonExacto } = await cargar();
  for (const v of SEGUROS) assert.equal(jsonExacto(v), JSON.stringify(v), JSON.stringify(v));
  const especiales = { u: undefined, f() {}, s: Symbol('x'), d: new Date(0), arr: [undefined, () => 1, NaN, Infinity] };
  assert.equal(jsonExacto(especiales), JSON.stringify(especiales));
  assert.equal(jsonExacto({ v: 1n, t: '1n' }), jsonExacto({ v: 1n, t: '1n' }), 'determinista');
  const ciclo = {}; ciclo.yo = ciclo;
  assert.throws(() => jsonExacto(ciclo), TypeError);
});

test('jsonExacto escribe BigInt como literal exacto y nunca altera cadenas parecidas', async () => {
  const { jsonExacto } = await cargar();
  const s = jsonExacto({ valor: BigInt(MAX), min: BigInt(MIN), nota: `${MAX}`, eco: '@@BIG_0@@', lista: [9007199254740993n] });
  assert.equal(s, `{"valor":${MAX},"min":${MIN},"nota":"${MAX}","eco":"@@BIG_0@@","lista":[9007199254740993]}`);
});

test('parseJsonExactoManual equivale a JSON.parse en enteros seguros y rechaza lo que JSON.parse rechaza', async () => {
  const { parseJsonExactoManual: p } = await cargar();
  for (const v of SEGUROS) {
    const t = JSON.stringify(v);
    assert.deepEqual(p(t), JSON.parse(t), t);
  }
  const t = ' { "a" : [ 1 , -2.5e3 , "x\\"\\u00f1" ] , "a" : 7 , "__proto__" : { "p" : 1 } } ';
  assert.deepEqual(p(t), JSON.parse(t));
  assert.equal(Object.getPrototypeOf(p(t)), Object.prototype, 'sin contaminación de prototipo');
  for (const malo of ['', '{', '[1,]', '{"a":1,}', '01', '1.', '.5', '+1', 'NaN', "'x'", '"\t"', '{"a" 1}', '[1] x', 'tru', '"\\x"', '-']) {
    assert.throws(() => JSON.parse(malo), SyntaxError, `nativo ${malo}`);
    assert.throws(() => p(malo), SyntaxError, `manual ${malo}`);
  }
});

test('enteros fuera del rango seguro llegan exactos como BigInt en ambos caminos', async () => {
  const m = await cargar();
  const t = `{"valor":${MAX},"min":${MIN},"x":9007199254740993,"seguro":9007199254740991,"dec":9007199254740993.5,"exp":1e400}`;
  for (const f of [m.parseJsonExacto, m.parseJsonExactoManual]) {
    const r = f(t);
    assert.equal(r.valor, BigInt(MAX));
    assert.equal(r.min, BigInt(MIN));
    assert.equal(r.x, 9007199254740993n);
    assert.equal(r.seguro, 9007199254740991);
    assert.equal(typeof r.dec, 'number', 'los decimales no se convierten');
    assert.equal(r.exp, Infinity);
  }
});

test('sin soporte de context.source: se detecta y el resultado sigue exacto (roundtrip bigint máximo)', async () => {
  const original = JSON.parse;
  JSON.parse = function (texto, reviver) {
    return reviver ? original.call(JSON, texto, (k, v) => reviver.call(this, k, v)) : original.call(JSON, texto);
  };
  let crudo = '';
  const srv = http.createServer((req, res) => {
    let b = '';
    req.on('data', (c) => { b += c; });
    req.on('end', () => { crudo = b; res.writeHead(200, { 'Content-Type': 'application/json' }); res.end(b); });
  });
  const puerto = await new Promise((r) => srv.listen(0, '127.0.0.1', () => r(srv.address().port)));
  try {
    const m = await cargar();
    assert.equal(m.PARSE_CON_FUENTE, false);
    assert.equal(m.parseJsonExacto(`{"v":${MAX}}`).v, BigInt(MAX));
    globalThis.window = { location: { origin: `http://127.0.0.1:${puerto}` } };
    const usuario = { getIdToken: async () => 'sintetico' };
    const r = await m.apiRequestJson('/api/v1/admin/observaciones', usuario, { method: 'POST', body: { valor: BigInt(MAX), nota: MAX } });
    assert.equal(crudo, `{"valor":${MAX},"nota":"${MAX}"}`);
    assert.equal(r.payload.valor, BigInt(MAX));
    assert.equal(r.payload.nota, MAX);
    const g = await m.apiFetchJson('/api/v1/localidades', usuario);
    assert.equal(g.payload, null, 'GET sin cuerpo JSON válido → null, no excepción');
  } finally {
    JSON.parse = original;
    srv.close();
    delete globalThis.window;
  }
});

test('con soporte nativo se detecta y usa context.source', async () => {
  const m = await cargar();
  assert.equal(m.PARSE_CON_FUENTE, true, 'Node 24 expone context.source');
});

test('__proto__ en el JSON es un dato propio: no muta prototipos (ambos caminos)', async () => {
  const m = await cargar();
  const t = '{"__proto__":{"contaminado":true},"a":{"__proto__":[1]},"constructor":{"prototype":{"x":1}}}';
  for (const f of [m.parseJsonExacto, m.parseJsonExactoManual, JSON.parse]) {
    const r = f(t);
    assert.equal(Object.getPrototypeOf(r), Object.prototype);
    assert.ok(Object.hasOwn(r, '__proto__'));
    assert.deepEqual(Object.keys(r), ['__proto__', 'a', 'constructor']);
    assert.equal(r.contaminado, undefined);
    assert.equal({}.contaminado, undefined, 'Object.prototype intacto');
    assert.equal(Object.getPrototypeOf(r.a), Object.prototype);
    assert.ok(Array.isArray(Object.getOwnPropertyDescriptor(r.a, '__proto__').value));
  }
  // jsonExacto vuelve a emitir la clave propia sin tocar prototipos.
  assert.equal(m.jsonExacto(m.parseJsonExactoManual('{"__proto__":{"b":1}}')), '{"__proto__":{"b":1}}');
});

test('límites y errores del analizador manual', async () => {
  const m = await cargar();
  const p = m.parseJsonExactoManual;
  const prof = m.JSON_MAX_PROFUNDIDAD;
  assert.equal(prof, 512);
  assert.doesNotThrow(() => p('['.repeat(prof) + ']'.repeat(prof)));
  assert.throws(() => p('['.repeat(prof + 1) + ']'.repeat(prof + 1)), /demasiado anidado/);
  assert.throws(() => p('{"a":'.repeat(prof + 1) + '1' + '}'.repeat(prof + 1)), /demasiado anidado/);
  assert.throws(() => p('['.repeat(100000)), SyntaxError, 'sin desbordar la pila');
  assert.throws(() => p(null), TypeError);
  for (const malo of ['"sin cierre', '"\\', '"\\u12"', '"a\nb"', '[1 2]', '{"a":1 "b":2}', '{1:2}', '[01]', '[-]', '[1e]', '[1.e1]', '"\\ud800"x']) {
    assert.throws(() => p(malo), SyntaxError, malo);
  }
  // Cadenas grandes y escapes válidos idénticos a JSON.parse.
  const largo = JSON.stringify({ t: 'x'.repeat(200000), e: '\\u00f1\\ud83d\\ude00\\"' });
  assert.deepEqual(p(largo), JSON.parse(largo));
  assert.equal(p('"\\ud800"'), JSON.parse('"\\ud800"'), 'surrogate suelto como JSON.parse');
  // Mensaje con posición, sin contenido del texto.
  assert.throws(() => p('[1,]'), (e) => e instanceof SyntaxError && /posición 3/.test(e.message) && !e.message.includes('['));
});
