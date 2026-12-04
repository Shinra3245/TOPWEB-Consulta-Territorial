import { test, expect } from '@playwright/test';

const LOCALIDAD_A = '110070001';
const LOCALIDAD_B = '110070102';
const API_DETALLE = `/api/v1/localidades/${LOCALIDAD_A}`;
const INPUT = '#filtro-periodo';
const MENSAJE = 'El periodo debe ser un año entero entre 1900 y 2100.';

async function abrirConsulta(page, localidad = LOCALIDAD_A) {
  await page.goto(`/consulta?rol=consulta${localidad ? `&localidad=${localidad}` : ''}`);
  await expect(page.locator(INPUT)).toBeEnabled();
  await expect(page.locator('[data-localidades-list] button').first()).toBeVisible();
}

async function escribirSinConfirmar(page, valor) {
  const input = page.locator(INPUT);
  await input.focus();
  await input.press('Control+A');
  await input.press('Backspace');
  if (valor !== '') await input.pressSequentially(valor);
  await expect(input).toBeFocused();
}

async function requestsSimuladas(page) {
  return page.evaluate(async () => (await fetch('/__sim/requests')).json());
}

async function esperarAbortada(page, pathname) {
  await expect.poll(async () => {
    const rows = await requestsSimuladas(page);
    return rows.some((row) => row.path === pathname && row.aborted);
  }, { timeout: 2_500 }).toBe(true);
}

test('rechaza periodo inválido durante input y descarta detalle anterior retrasado; recupera al confirmar 2020', async ({ page }) => {
  const pendingDetail = page.waitForRequest((request) =>
    request.url().includes(API_DETALLE) && request.url().includes('periodo=2020'));
  await abrirConsulta(page);
  await pendingDetail;

  let cambios = 0;
  await page.locator(INPUT).evaluate((el) => el.addEventListener('change', () => { window.__cambiosPeriodo = (window.__cambiosPeriodo || 0) + 1; }));
  await escribirSinConfirmar(page, '1800');
  await expect(page.locator('[data-consulta-error]')).toContainText(MENSAJE);
  await expect(page.locator(INPUT)).toHaveAttribute('aria-invalid', 'true');
  await expect(page.locator('[data-detalle-tbody]')).toContainText(MENSAJE);
  cambios = await page.evaluate(() => window.__cambiosPeriodo || 0);
  expect(cambios).toBe(0);
  await esperarAbortada(page, API_DETALLE);

  await page.waitForTimeout(1_350);
  await expect(page.locator('[data-detalle-tbody]')).toContainText(MENSAJE);
  await expect(page.locator('[data-detalle-tbody]')).not.toContainText('378,143');

  // Confirma el valor inválido mediante blur nativo, sin habilitar una consulta.
  await page.locator('#filtro-localidad').click();
  await expect(page.locator('[data-consulta-error]')).toContainText(MENSAJE);
  await expect.poll(() => page.evaluate(() => window.__cambiosPeriodo || 0)).toBe(1);
  const recoveredDetail = page.waitForRequest((request) => request.url().includes(`${API_DETALLE}?periodo=2020`));
  await escribirSinConfirmar(page, '2020');
  await page.locator('#filtro-localidad').click();
  await recoveredDetail;
  await expect(page.locator(INPUT)).not.toHaveAttribute('aria-invalid', 'true');
  await expect(page.locator('[data-consulta-error]')).toBeHidden();
  await expect(page.locator('[data-detalle-tbody]')).toContainText('378,143', { timeout: 3_000 });
});

test('respuesta de detalle previa no repuebla datos tras confirmar 1800 con blur nativo', async ({ page }) => {
  const pendingDetail = page.waitForRequest((request) =>
    request.url().includes(API_DETALLE) && request.url().includes('periodo=2020'));
  await abrirConsulta(page);
  await pendingDetail;
  await escribirSinConfirmar(page, '1800');
  await page.locator('#filtro-localidad').click();
  await expect(page.locator('[data-consulta-error]')).toContainText(MENSAJE);
  await page.waitForTimeout(1_350);
  await expect(page.locator('[data-detalle-tbody]')).toContainText(MENSAJE);
  await expect(page.locator('[data-detalle-tbody]')).not.toContainText('378,143');
  await esperarAbortada(page, API_DETALLE);
});

for (const [nombre, valor] of [['vacío', ''], ['decimal', '2020.5'], ['fuera de rango', '1800']]) {
  test(`muestra error accesible y bloquea acciones con periodo ${nombre}`, async ({ page }) => {
    await abrirConsulta(page, '');
    await escribirSinConfirmar(page, valor);
    await expect(page.locator(INPUT)).toHaveAttribute('aria-invalid', 'true');
    await expect(page.locator('[data-consulta-error]')).toContainText(MENSAJE);
    await expect(page.locator('[data-btn-comparar]')).toBeDisabled();
    await expect(page.locator('[data-btn-pdf-localidad]')).toBeDisabled();
  });
}

test('cambio de periodo invalida una comparación en vuelo y no pinta respuesta anterior', async ({ page }) => {
  await abrirConsulta(page, '');
  await page.locator('#selector-a').selectOption(LOCALIDAD_A);
  await page.locator('#selector-b').selectOption(LOCALIDAD_B);
  const pending = page.waitForRequest((request) => request.url().includes('/api/v1/comparaciones'));
  await page.locator('[data-btn-comparar]').click();
  await pending;
  await escribirSinConfirmar(page, '1800');
  await expect(page.locator('[data-consulta-error]')).toContainText(MENSAJE);
  await esperarAbortada(page, '/api/v1/comparaciones');
  await page.waitForTimeout(1_350);
  await expect(page.locator('[data-comparacion-wrap]')).toBeHidden();
  await expect(page.locator('[data-comparacion-tbody]')).not.toContainText('378,143');
});

test('periodo inválido aborta un PDF individual pendiente', async ({ page }) => {
  await abrirConsulta(page);
  await expect(page.locator('[data-detalle-tbody]')).toContainText('378,143', { timeout: 3_000 });
  const pdfReq = page.waitForRequest((request) => request.url().includes(`/api/v1/fichas/localidades/${LOCALIDAD_A}/pdf`));
  await page.locator('[data-btn-pdf-localidad]').click();
  await pdfReq;
  await escribirSinConfirmar(page, '1800');
  await expect(page.locator('[data-consulta-error]')).toContainText(MENSAJE);
  await esperarAbortada(page, `/api/v1/fichas/localidades/${LOCALIDAD_A}/pdf`);
});

test('marcador activa selección con Enter y Space y muestra nombre hostil como texto', async ({ page }) => {
  await abrirConsulta(page, '');
  const marcadorB = page.locator(`#mapa-consulta [aria-label="Seleccionar Gasca (CVEGEO ${LOCALIDAD_B})"]`);
  await marcadorB.focus();
  await marcadorB.press('Enter');
  await expect(page.locator('[data-detalle-nombre]')).toContainText('Gasca (Celaya)', { timeout: 3_000 });

  const marcadorA = page.locator(`#mapa-consulta [aria-label="Seleccionar Celaya (CVEGEO ${LOCALIDAD_A})"]`);
  await marcadorA.focus();
  await marcadorA.press('Space');
  await expect(page.locator('[data-detalle-nombre]')).toContainText('Celaya (Celaya)', { timeout: 3_000 });

  const hostil = page.locator('#mapa-consulta [aria-label*="onerror"]');
  await hostil.focus();
  await hostil.press('Enter');
  await expect(page.locator('[data-detalle-nombre]')).toContainText('<img src=x onerror=alert(1)>', { timeout: 3_000 });
  await expect(page.locator('[data-detalle-nombre] img, #mapa-consulta img[src="x"], #mapa-consulta [onerror]')).toHaveCount(0);
});
