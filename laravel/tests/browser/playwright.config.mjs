import { defineConfig } from '@playwright/test';

const appUrl = 'http://127.0.0.1:18120';
const testUrl = 'http://127.0.0.1:18121';

export default defineConfig({
  testDir: '.',
  testMatch: '*.spec.mjs',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: 'list',
  outputDir: '/tmp/consulta-territorial-playwright-results',
  use: {
    baseURL: testUrl,
    browserName: 'chromium',
    headless: true,
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: 'php artisan serve --host=127.0.0.1 --port=18120',
      cwd: '../..',
      url: `${appUrl}/consulta`,
      reuseExistingServer: false,
      timeout: 30_000,
      env: {
        APP_ENV: 'testing',
        APP_DEBUG: 'false',
        APP_KEY: 'base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=',
        APP_URL: appUrl,
        DB_CONNECTION: 'sqlite',
        DB_DATABASE: ':memory:',
        SESSION_DRIVER: 'array',
        CACHE_STORE: 'array',
        QUEUE_CONNECTION: 'sync',
        FIREBASE_PROJECT_ID: 'consulta-simulado',
        FIREBASE_API_KEY: 'test-key-public',
        FIREBASE_AUTH_DOMAIN: 'consulta-simulado.firebaseapp.com',
        FIREBASE_APP_ID: '1:123456:web:simulada',
      },
    },
    {
      command: 'node tests/ui-simulado/servidor-simulado.mjs',
      cwd: '../..',
      url: `${testUrl}/consulta?rol=consulta`,
      reuseExistingServer: false,
      timeout: 30_000,
      env: {
        LARAVEL_ORIGEN: appUrl,
        PUERTO: '18121',
        CT_SIMULATED_API_DELAY_MS: '1200',
      },
    },
  ],
});
