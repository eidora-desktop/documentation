const { test, expect } = require('@playwright/test');
const { guides, workspaces } = require('./guides.cjs');

function groupFor(page, url) {
  return page.locator(`.workspace-nav:has(a[href="${url}"])`);
}

test('Embeddings opens from the keyboard and stays expanded on topic pages', async ({ page }) => {
  await page.goto('/assets.html');
  const workspace = groupFor(page, 'embeddings.html');
  const toggle = workspace.locator('summary');
  await expect(toggle).toHaveText('Embeddings');
  await expect(workspace.locator('a:visible')).toHaveCount(0);
  await toggle.focus();
  await page.keyboard.press('Enter');
  await expect(workspace.locator('a:visible')).toHaveCount(8);
  await page.keyboard.press('Tab');
  await expect(workspace.getByText('Overview')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('h1')).toHaveText('Embeddings');
  await workspace.getByText('Running models').click();
  await expect(workspace.locator('[aria-current="page"]')).toHaveText('Running models');
  await expect(workspace.locator('[aria-current="page"]')).toBeVisible();
  await page.locator('.toc a[href="#combine"]').click();
  await expect(page.locator('#combine')).toBeInViewport();
  await page.locator('.breadcrumb a').click();
  await expect(workspace.locator('[aria-current="page"]')).toHaveText('Overview');
  await groupFor(page, 'metadata.html').locator('summary').click();
  await page.getByRole('link', { name: 'Overview of Metadata' }).click();
  await expect(page.locator('h1')).toHaveText('Metadata');
  await expect(workspace.locator('a:visible')).toHaveCount(0);
});

test('mobile Contents and On this page navigate independently', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/index.html');
  const contents = page.locator('.docs-menu > summary');
  await contents.click();
  await groupFor(page, 'embeddings.html').locator('summary').click();
  await page.locator('.workspace-nav a[href="clustering.html"]').click();
  await expect(page.locator('h1')).toHaveText('Clustering');
  await expect(page.locator('.workspace-nav:visible')).toHaveCount(0);
  await page.locator('.page-contents summary').click();
  await page.locator('.page-contents a[href="#methods"]').click();
  await expect(page.locator('#methods')).toBeInViewport();
  await contents.click();
  await expect(page.locator('.workspace-nav [aria-current="page"]')).toBeVisible();
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(page.locator('.toc')).toBeVisible();
  await expect(page.locator('.page-contents')).not.toBeVisible();
});

// Keep the original bookmarks independent of the generated navigation.
const bookmarks = {
  projects: 'open create save rename-delete settings free-space methods',
  assets: 'add link imported-vectors previews manage-previews maintain',
  embeddings: 'models model-zoo-controls run run-model-controls model-execution-image model-execution-key compare import met-preview export export-vectors vector-format reduce clusters',
  metadata: 'embeddings-workflow import link relationships inspect replace groups export',
  discovery: 'projections new-projection-controls navigate canvas-export inspect layers tooltip-settings pin-settings preview-layer filters advanced-query appearance gradients slicer transform groups neighbors met-neighbor workflow snapshots snapshot-controls',
  figures: 'create edit-plots layout text markers-legends comparison export animation',
  troubleshooting: 'installation project example items matching jobs canvas figures gif-playback'
};
for (const [overview, ids] of Object.entries(bookmarks)) {
  test(`former ${overview} bookmarks reach their topics under a repository prefix`, async ({ page }) => {
    const root = 'http://127.0.0.1:4174/_site/';
    const url = root + overview + '.html';
    await page.goto(url);
    const links = await page.locator('.moved-sections a').evaluateAll(nodes =>
      Object.fromEntries(nodes.map(a => [a.id, a.getAttribute('href')])));
    for (const id of ids.split(' ')) {
      expect(links[id]).toContain(`.html#${id}`);
      await page.goto(url + '#' + id, { waitUntil: 'commit' });
      await expect(page).toHaveURL(root + links[id]);
      await expect(page.locator('#' + id)).toBeInViewport();
    }
  });
}

test('a late Discovery topic stays in view on short screens and in mobile Contents', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 660 });
  await page.goto('/snapshots.html');
  await expect(page.locator('.sidebar [aria-current]')).toBeInViewport({ ratio: 1 });
  await expect(page.locator('h1')).toBeInViewport();
  await page.setViewportSize({ width: 390, height: 740 });
  const contents = page.locator('.docs-menu > summary');
  await contents.click();
  await expect(page.locator('.sidebar [aria-current]')).toBeInViewport({ ratio: 1 });
  await expect(contents).toBeInViewport();
  await contents.click();
  await expect(page.locator('h1')).toBeInViewport();
  await page.goto('/discovery.html#panels');
  await expect(page.locator('#panels')).toBeInViewport();
});

test('old bookmarks and topic links work without JavaScript', async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto('http://127.0.0.1:4173/embeddings.html#met-preview');
  await expect(page.locator('.moved-sections a:visible')).toHaveCount(1);
  await page.locator('#met-preview').click();
  await expect(page).toHaveURL(/importing-vectors\.html#met-preview$/);
  await page.locator('.workspace-nav a[href="vector-data.html"]').click();
  await expect(page.locator('h1')).toHaveText('Vector Data');
  await context.close();
});

test('previous and next guide links follow the sidebar order', async ({ page }) => {
  for (const [index, [url]] of guides.entries()) {
    await page.goto(`/${url}`);
    const parent = workspaces.find(([path, , topics]) =>
      topics && (path === url || topics.some(([child]) => child === url)));
    await expect(page.locator('.workspace-nav[open]')).toHaveCount(parent ? 1 : 0);
    if (parent) {
      const group = groupFor(page, parent[0]);
      await expect(group).toHaveAttribute('open', '');
      await expect(group.locator('[aria-current]')).toHaveAttribute('href', url);
    }
    const sections = await page.locator('main section').evaluateAll(nodes =>
      nodes.map(section => ['#' + section.id, section.querySelector('h2').textContent]));
    for (const list of ['.page-contents', '.toc']) {
      expect(await page.locator(list + ' a').evaluateAll(links =>
        links.map(link => [link.getAttribute('href'), link.textContent]))).toEqual(sections);
    }
    const navigation = page.getByRole('navigation', { name: 'Guide navigation', exact: true });
    await expect(navigation).toHaveCount(1);
    for (const [relation, offset, label] of [['prev', -1, 'Previous'], ['next', 1, 'Next']]) {
      const target = guides[index + offset];
      const link = navigation.locator(`a[rel="${relation}"]`);
      if (!target) {
        await expect(link).toHaveCount(0);
      } else {
        await expect(link).toHaveAttribute('href', target[0]);
        await expect(link).toHaveText(new RegExp(`${label}\\s*${target[1]}`));
      }
    }
    for (const width of [1440, 768, 390, 320]) {
      await page.setViewportSize({ width, height: 900 });
      expect(await navigation.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    }
  }
  await page.goto('/installation.html');
  const navigation = page.getByRole('navigation', { name: 'Guide navigation', exact: true });
  await navigation.locator('a[rel="next"]').click();
  await expect(page).toHaveURL(/\/quick-start\.html$/);
  await navigation.locator('a[rel="prev"]').click();
  await expect(page).toHaveURL(/\/installation\.html$/);
});
