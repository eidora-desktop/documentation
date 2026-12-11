const { test, expect } = require('@playwright/test');

test('control crops and outlines stay aligned at narrow and desktop widths and when enlarged', async ({ page }) => {
  for (const [guide, name] of [['model-zoo', 'model-browser'], ['clustering', 'clusters'], ['item-details', 'selection']]) {
    await page.goto('/' + guide + '.html');
    const link = page.locator('[data-control="' + name + '"]');
    const alignment = frame => frame.evaluate(async el => {
      const [base, overlay] = el.querySelectorAll('img');
      await Promise.all([base.decode(), overlay.decode()]);
      const box = el.getBoundingClientRect();
      const image = base.getBoundingClientRect();
      const marks = overlay.getBoundingClientRect();
      const scale = image.width / (base.naturalWidth / 2);
      const offset = axis => Number(el.style.getPropertyValue('--' + axis)) * scale;
      return Math.max(Math.abs(image.left + offset('x') - marks.left),
        Math.abs(image.top + offset('y') - marks.top),
        Math.abs(overlay.naturalWidth * scale - box.width),
        Math.abs(overlay.naturalHeight * scale - box.height),
        Math.abs(marks.width - box.width), Math.abs(marks.height - box.height));
    });
    for (const width of [1440, 320]) {
      await page.setViewportSize({ width, height: 820 });
      await link.scrollIntoViewIfNeeded();
      expect(await alignment(link)).toBeLessThan(0.5);
    }
    const overlay = await link.locator('.annotations').getAttribute('src');
    const anchor = await link.evaluate(el => el.closest('section').id);
    await link.focus();
    await page.keyboard.press('Enter');
    const full = page.locator('.control-scroll .control-detail');
    await expect(full).toBeVisible();
    expect(await alignment(full)).toBeLessThan(0.5);
    for (const width of [320, 1440, 390]) {
      await page.setViewportSize({ width, height: 820 });
      await expect.poll(() => full.evaluate(el => {
        const frame = el.parentElement;
        const mark = el.getBoundingClientRect().left + Number(frame.dataset.first);
        const bounds = frame.getBoundingClientRect();
        return mark >= bounds.left && mark <= bounds.right;
      })).toBe(true);
    }
    await expect(full.locator('.annotations')).toHaveAttribute('src', overlay.split('/').pop());
    expect(await full.locator('.control-source').evaluate(img => img.width === img.naturalWidth)).toBe(true);
    await expect(page.locator('nav a[href="../../' + guide + '.html#' + anchor + '"]')).toBeVisible();
  }
});
