import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: './tests',
  timeout: 12000,
  testMatch: '**/*.spec.js',
  use: {
    baseURL: 'http://127.0.0.1:4178',
    viewport: { width: 1366, height: 850 },
    locale: 'fr-FR',
  },
  webServer: {
    command: 'npm run start -- --host 127.0.0.1 --port 4178 --strictPort',
    url: 'http://127.0.0.1:4178/',
    timeout: 30000,
  },
})
