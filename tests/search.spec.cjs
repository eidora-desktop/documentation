const { test, expect } = require('@playwright/test');
const fs = require('node:fs');
const path = require('node:path');
const { gunzipSync } = require('node:zlib');

const { guides, workspaces, directLinks } = require('./guides.cjs');

async function expandMetadata(page) {
  await expect(page.locator('.sidebar a:visible')).toHaveCount(directLinks);
  const [, , topics] = workspaces.find(([url]) => url === 'metadata.html');
  await page.locator('.workspace-nav').getByText('Metadata', { exact: true }).click();
  await expect(page.locator('.sidebar a:visible')).toHaveCount(directLinks + 1 + topics.length);
}

test.afterEach(async ({ page }, info) => {
  if (info.status !== info.expectedStatus) {
    console.log('Load diagnostic', await page.evaluate(() => ({
      ready: document.readyState,
      support: !!window.HTMLDialogElement,
      triggerHidden: document.querySelector('.search-trigger')?.hidden,
      dialog: !!document.querySelector('.search-dialog'),
      scripts: [...document.scripts].map(script => script.src),
      resources: performance.getEntriesByType('resource').filter(entry => entry.name.endsWith('.js')).map(entry => entry.toJSON())
    })));
  }
});

async function openSearch(page, url = '/index.html') {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('requestfailed', request => errors.push(`${request.url()}: ${request.failure().errorText}`));
  await page.goto(url);
  expect(errors).toEqual([]);
  await page.getByRole('button', { name: 'Search docs', exact: true }).click();
  await expect(page.getByRole('searchbox')).toBeFocused();
}

test('the generated index contains exactly the guide content and section anchors', async () => {
  const fragments = fs.readdirSync('_site/pagefind/fragment').map(name => {
    const raw = gunzipSync(fs.readFileSync(path.join('_site/pagefind/fragment', name))).toString();
    return JSON.parse(raw.slice(raw.indexOf('{')));
  });
  expect(fragments.map(fragment => fragment.url.replace(/^\//, '')).sort()).toEqual(guides.map(([url]) => url).sort());
  for (const fragment of fragments) {
    expect(fragment.content).not.toMatch(/draft for review|this section has moved/i);
    expect(fragment.content).not.toContain('On this page');
    expect(fragment.content).not.toContain('Search docs');
    expect(fragment.anchors.length).toBeGreaterThan(0);
  }
  for (const name of ['README.md', 'AGENTS.md', 'package.json', 'scripts', 'docs', 'tests', 'node_modules', '.git']) {
    expect(fs.existsSync(path.join('_site', name))).toBe(false);
  }
});

test('loads search on demand and links to a matching task', async ({ page }) => {
  const requests = [];
  page.on('request', request => requests.push(request.url()));
  await page.goto('/index.html');
  expect(requests.some(url => url.includes('/pagefind/'))).toBe(false);
  await page.getByRole('button', { name: 'Search docs', exact: true }).click();
  await page.getByRole('searchbox').fill('match source records');
  const link = page.locator('.search-results a[href$="linking-records.html#link"]');
  await expect(link).toBeVisible();
  await expect(page.locator('.search-results mark').first()).toBeVisible();
  await link.click();
  await expect(page).toHaveURL(/linking-records\.html#link$/);
  await expect(page.locator('#link')).toBeInViewport();
  expect(requests.every(url => url.startsWith('http://127.0.0.1:4173/'))).toBe(true);
});

test('search opens a section on an Embeddings topic page', async ({ page }) => {
  await openSearch(page);
  await page.getByRole('searchbox').fill('spot duplicates');
  await page.locator('.search-results a[href$="importing-vectors.html#met-preview"]').click();
  await expect(page.locator('#met-preview')).toBeInViewport();
  await expect(page.locator('.workspace-nav [aria-current="page"]')).toHaveText('Importing vectors');
});

test('keyboard focus stays in the dialog and returns to the trigger', async ({ page }) => {
  await openSearch(page);
  await page.keyboard.press('Shift+Tab');
  await expect(page.getByRole('button', { name: 'Close search' })).toBeFocused();
  await page.keyboard.press('Shift+Tab');
  await expect(page.getByRole('searchbox')).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(page.getByRole('button', { name: 'Search docs', exact: true })).toBeFocused();
});

test('a same-page result closes the dialog and focuses the section', async ({ page }) => {
  await openSearch(page, '/linking-records.html');
  await page.getByRole('searchbox').fill('match source records');
  await page.locator('.search-results a[href$="linking-records.html#link"]').click();
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await expect(page.locator('#link')).toBeFocused();
  await expect(page.locator('#link')).toBeInViewport();
});

test('handles empty queries, no results and more results', async ({ page }) => {
  await openSearch(page);
  await page.getByRole('searchbox').fill('qzxvjkqzxvjk');
  await expect(page.getByRole('status')).toContainText('No results');
  await page.getByRole('searchbox').fill('items');
  await expect(page.locator('.search-results > li')).toHaveCount(5);
  await page.getByRole('button', { name: 'Show more results' }).click();
  await expect(page.locator('.search-results > li')).toHaveCount(10);
  await expect(page.locator('.search-results > li').nth(5).locator('h3 a')).toBeFocused();
  await page.getByRole('searchbox').fill('');
  await expect(page.getByRole('status')).toHaveText('Type to find a page or task.');
  await expect(page.locator('.search-results > li')).toHaveCount(0);
});

test('does not replace a new query with slower old results', async ({ page }) => {
  await page.route('**/pagefind/fragment/**', async route => {
    await new Promise(resolve => setTimeout(resolve, 300));
    await route.continue();
  });
  await openSearch(page);
  await page.getByRole('searchbox').fill('metadata');
  await page.waitForRequest('**/pagefind/fragment/**');
  await page.getByRole('searchbox').fill('qzxvjkqzxvjk');
  await expect(page.getByRole('status')).toContainText('No results');
  // Let the deliberately delayed old response arrive.
  await page.waitForTimeout(500);
  await expect(page.locator('.search-results > li')).toHaveCount(0);
});

test('missing search assets leave a useful error and working navigation', async ({ page }) => {
  await page.route('**/pagefind/**', route => route.abort());
  await openSearch(page);
  await page.getByRole('searchbox').fill('metadata');
  await expect(page.getByRole('status')).toContainText('Search is unavailable');
  await page.getByRole('button', { name: 'Close search' }).click();
  await expandMetadata(page);
});

test('works at a repository prefix without root-relative search assets or results', async ({ page }) => {
  const requests = [];
  page.on('request', request => requests.push(request.url()));
  await openSearch(page, 'http://127.0.0.1:4174/_site/index.html');
  await page.getByRole('searchbox').fill('match source records');
  const link = page.locator('.search-results a[href$="linking-records.html#link"]');
  await expect(link).toHaveAttribute('href', '/_site/linking-records.html#link');
  await link.click();
  await expect(page).toHaveURL('http://127.0.0.1:4174/_site/linking-records.html#link');
  expect(requests.every(url => url.startsWith('http://127.0.0.1:4174/_site/'))).toBe(true);
});

test('all pages keep usable desktop and narrow navigation and search', async ({ page }, testInfo) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  for (const [guide] of guides) {
    await page.goto(`/${guide}`);
    await expect(page.locator('.sidebar [aria-current="page"]')).toHaveCount(1);
    for (const width of [1440, 768, 390, 320]) {
      await page.setViewportSize({ width, height: 900 });
      await expect(page.getByRole('button', { name: 'Search docs', exact: true })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      if (guide === 'index.html' && width !== 768) {
        await page.screenshot({ path: testInfo.outputPath(`guide-${width}.png`) });
      }
    }
  }
  expect(errors).toEqual([]);
});

test('search results fit desktop and narrow layouts', async ({ page }, testInfo) => {
  await openSearch(page);
  await page.getByRole('searchbox').fill('lasso');
  await expect(page.locator('.search-results > li').first()).toBeVisible();
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    const dialog = page.getByRole('dialog');
    expect(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    await expect(page.getByRole('button', { name: 'Close search' })).toBeVisible();
    await page.screenshot({ path: testInfo.outputPath(`search-${width}.png`) });
  }
});

test('without JavaScript, the guide and mobile Contents remain available', async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  await page.goto('http://127.0.0.1:4173/index.html');
  await expect(page.locator('.search-trigger')).not.toBeVisible();
  await expandMetadata(page);
  await page.locator('.sidebar a[href="metadata.html"]').click();
  await expect(page.locator('h1')).toHaveText('Metadata');
  await context.close();
});
