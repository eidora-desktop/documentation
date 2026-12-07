const { test, expect } = require('@playwright/test');
const fs = require('node:fs');

const guides = JSON.parse(fs.readFileSync('navigation.json')).flatMap(group => group.pages);

test('previous and next guide links follow the sidebar order', async ({ page }) => {
  for (const [index, [url]] of guides.entries()) {
    await page.goto(`/${url}`);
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
