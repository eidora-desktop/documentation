const { defineConfig } = require('@playwright/test');

module.exports = defineConfig({
  testDir: './tests',
  fullyParallel: true,
  workers: 2,
  reporter: 'list',
  // Keep review captures and logs out of the publishable site.
  outputDir: process.env.PLAYWRIGHT_OUTPUT_DIR || 'test-results',
  use: {
    baseURL: 'http://127.0.0.1:4173',
    browserName: 'chromium',
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined,
    viewport: { width: 1440, height: 1000 }
  },
  webServer: [
    {
      command: 'python3 -m http.server 4173 --bind 127.0.0.1 --directory _site',
      url: 'http://127.0.0.1:4173',
      reuseExistingServer: !process.env.CI
    },
    {
      // Also exercise a repository-style prefix, with no root-level pagefind/.
      command: 'python3 -m http.server 4174 --bind 127.0.0.1',
      url: 'http://127.0.0.1:4174/_site/',
      reuseExistingServer: !process.env.CI
    }
  ]
});
