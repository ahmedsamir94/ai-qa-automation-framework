import { defineConfig, devices } from '@playwright/test';

const port = process.env.DEMO_PORT ?? '4173';
const url = `http://127.0.0.1:${port}`;
const python = process.env.PYTHON ?? 'python3';

export default defineConfig({
  testDir: './tests',
  // Two runs at the same time need a port and a folder each.
  outputDir: `test-results/${port}`,
  // Every test makes its own customer and products, so all of them can run side by side.
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  workers: process.env.CI ? 2 : 4,
  // No retries: a test that passes only the second time is a finding, not a pass.
  retries: 0,
  reporter: [['list'], ['./support/reporter.js']],
  use: {
    baseURL: url,
    trace: 'retain-on-failure',
    screenshot: 'on',
    actionTimeout: 10_000,
  },
  // The shop starts and stops with the tests. DEMO_FAULT plants a fault in it.
  webServer: {
    command: `${python} -m demo_shop --port ${port} --data build/shop-${port}`,
    cwd: '../..',
    url,
    reuseExistingServer: false,
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
    // A phone has no Tab key, so it leaves the keyboard test out.
    { name: 'phone', use: { ...devices['iPhone 15'] }, grepInvert: /with the keyboard only/ },
  ],
});
