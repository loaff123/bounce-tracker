import { defineConfig } from '@playwright/test';

const remote = process.env.DEMO_URL;
const baseURL = remote || 'http://127.0.0.1:4173/bounce-tracker/';
export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.spec.js',
  timeout: remote ? 120_000 : 35_000,
  expect: { timeout: remote ? 30000 : 5000 },
  workers: 2,
  use: {
    baseURL,
    launchOptions: { executablePath: process.env.CHROMIUM_PATH || undefined },
  },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1440, height: 900 } } },
    { name: 'mobile', use: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } },
  ],
  webServer: remote
    ? undefined
    : {
        command: 'node scripts/serve.mjs',
        url: baseURL,
        reuseExistingServer: true,
      },
});
