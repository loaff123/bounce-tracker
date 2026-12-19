import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';

const cases = JSON.parse(readFileSync('public/tracking.json'));
const source = 'https://github.com/loaff123/bounce-tracker';
async function verifyFrame(page, key, n) {
  const clip = cases[key],
    f = clip.frames[n];
  const video = page.locator('#frame');
  await expect(video).toHaveAttribute(
    'src',
    (key === 'real' ? 'real' : 'court') + '/' + String(n).padStart(3, '0') + '.webp',
  );
  await video.evaluate((img) => img.decode());
  await expect(page.locator('#scrubber')).toHaveValue(String(n));
  await expect(page.locator('#clock')).toHaveText(f.t.toFixed(3));
  await expect(page.locator('#cursor')).toHaveAttribute('data-time', String(f.t));
  const geometry = await page.evaluate(
    ({ clip, n }) => {
      const img = document.querySelector('#frame').getBoundingClientRect();
      const ring = document.querySelector('#ring')?.getBoundingClientRect();
      const scale = Math.max(img.width / clip.width, img.height / clip.height);
      const f = clip.frames[n],
        svg = document.querySelector('#chart');
      const zoomed = !!document.querySelector('.fitted');
      const t0 = clip.frames[zoomed ? clip.fit.incoming.start : 0].t;
      const t1 = clip.frames[zoomed ? clip.fit.outgoing.end : clip.frames.length - 1].t;
      const view = svg.viewBox.baseVal;
      const left = view.width < 410 || view.height < 240 ? 30 : 38;
      const right = view.width - (left === 30 ? 9 : 15);
      const x = left + ((f.t - t0) / (t1 - t0)) * (right - left);
      const cursor = document.querySelector('#cursor').transform.baseVal.getItem(0).matrix.e;
      return {
        delta: Math.abs(cursor - x),
        overflow: document.documentElement.scrollWidth - innerWidth,
        dx:
          ring &&
          Math.abs(ring.x + ring.width / 2 - img.x - img.width / 2 - (f.x - clip.width / 2) * scale),
        dy:
          ring &&
          Math.abs(ring.y + ring.height / 2 - img.y - img.height / 2 - (f.y - clip.height / 2) * scale),
      };
    },
    { clip, n },
  );
  expect(geometry.delta).toBeLessThan(0.1);
  expect(geometry.overflow).toBeLessThanOrEqual(0);
  if (f.x === null) await expect(page.locator('#ring')).toHaveCount(0);
  else {
    expect(geometry.dx).toBeLessThan(1);
    expect(geometry.dy).toBeLessThan(1);
  }
}

test('Inspect, step, play, change language, lose the track, reset', async ({ page, baseURL }, info) => {
  const errors = [];
  page.on('pageerror', (err) => errors.push(err.message));
  page.on('requestfailed', (req) => errors.push(req.url() + ' ' + req.failure()?.errorText));
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(msg.text());
  });
  page.on('response', (r) => {
    if (r.status() >= 400) errors.push(r.status() + ' ' + r.url());
  });
  const response = await page.goto('./');
  expect(response.status()).toBe(200);
  expect(page.url()).toBe(baseURL);
  await page.evaluate(() => document.fonts.ready);
  await verifyFrame(page, 'clean', 36);
  const capture = async (suffix) => {
    if (!process.env.SAVE_SHOTS) return;
    await page.mouse.move(1, 1);
    await page.screenshot({ path: process.env.SAVE_SHOTS + '/' + info.project.name + suffix + '.png' });
  };
  await capture('');
  await page.getByRole('button', { name: 'Show the bounce' }).click();
  await expect(page.locator('.result strong')).toHaveText('77.8%');
  await expect(page.locator('.fitted')).toHaveCount(2);
  await verifyFrame(page, 'clean', 36);
  await capture('-result');
  for (const [key, i] of [
    ['ArrowLeft', 35],
    ['ArrowRight', 36],
    ['ArrowRight', 37],
  ]) {
    await page.keyboard.press(key);
    await verifyFrame(page, 'clean', i);
    await expect(page.locator('.result strong')).toHaveText('77.8%');
  }
  const original = page.viewportSize();
  await page.setViewportSize(
    original.width > 700 ? { width: 390, height: 844 } : { width: 1440, height: 900 },
  );
  await page.waitForFunction(
    () =>
      Math.abs(
        document.querySelector('#chart').viewBox.baseVal.width -
          document.querySelector('#graph').clientWidth,
      ) < 1,
  );
  await verifyFrame(page, 'clean', 37);
  await page.setViewportSize(original);
  await page.locator('#speed').selectOption('0.25');
  await page.locator('#overlay').click();
  await expect(page.locator('#overlaySvg')).toBeHidden();
  await page.locator('#zh').click();
  await expect(page.locator('h1')).toContainText('反弹');
  await expect(page.locator('#counter')).toHaveText('帧 037');
  await expect(page.locator('#speed')).toHaveValue('0.25');
  await expect(page.locator('#overlay')).toHaveAttribute('aria-checked', 'false');
  await expect(page.locator('.result')).toContainText('77.8%');
  await page.locator('#overlay').click();
  await page.locator('#method summary').click();
  await expect(page.locator('#method table tr')).toHaveCount(4);
  await page.locator('#reset').click();
  await expect(page.locator('#zh')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('.result')).toHaveCount(0);
  await expect(page.locator('#speed')).toHaveValue('0.5');
  await verifyFrame(page, 'clean', 36);
  await page.locator('#en').click();
  await page.locator('#scrubber').fill('14');
  await verifyFrame(page, 'clean', 14);
  await page.locator('#play').click();
  await expect(page.locator('#scrubber')).not.toHaveValue('14');
  await page.locator('#play').click();
  await expect(page.locator('#play')).toHaveAttribute('aria-label', 'Play');
  const paused = await page.locator('#scrubber').inputValue();
  await page.waitForTimeout(100);
  await expect(page.locator('#scrubber')).toHaveValue(paused);
  await page.locator('[data-case=gap]').click();
  await verifyFrame(page, 'gap', 36);
  await expect(page.locator('.warning')).toContainText('No estimate');
  await expect(page.locator('#overlaySvg polyline')).toHaveCount(4);
  await expect(page.locator('#post')).toBeVisible();
  await page.getByRole('button', { name: 'Before the gap' }).click();
  await verifyFrame(page, 'gap', 22);
  await page.locator('#next').click();
  await verifyFrame(page, 'gap', 23);
  await page.locator('#focus').click();
  await verifyFrame(page, 'gap', 36);
  await page.locator('[data-case=real]').click();
  await expect(page.locator('.warning')).toContainText('Motion blur');
  await verifyFrame(page, 'real', 17);
  await page.getByRole('button', { name: 'Before the gap' }).click();
  await verifyFrame(page, 'real', 15);
  await page.getByRole('button', { name: 'Jump to gap' }).click();
  await verifyFrame(page, 'real', 17);
  await page.locator('#scrubber').fill('26');
  await verifyFrame(page, 'real', 26);
  await page.locator('#reset').click();
  await verifyFrame(page, 'clean', 36);
  await expect(page.locator('#source')).toHaveAttribute('href', source);
  await expect(page.locator('[data-case=clean]')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('#overlay')).toHaveAttribute('aria-checked', 'true');
  // A past networkidle event can precede the real clip's dynamic preload.
  const expected = [
    'post.webp',
    ...['clean', 'real'].flatMap((key) =>
      cases[key].frames.map(
        (_, i) => (key === 'real' ? 'real/' : 'court/') + String(i).padStart(3, '0') + '.webp',
      ),
    ),
  ].map((path) => new URL(path, baseURL).href);
  await expect
    .poll(async () =>
      page.evaluate((urls) => {
        const complete = new Set(
          performance
            .getEntriesByType('resource')
            .filter((e) => e.decodedBodySize > 0)
            .map((e) => e.name),
        );
        return urls.filter((url) => !complete.has(url));
      }, expected),
    )
    .toEqual([]);
  const files = await page.evaluate(() => performance.getEntriesByType('resource').map((e) => e.name));
  expect(files.every((url) => url.startsWith(baseURL))).toBeTruthy();
  expect(new Set(files.filter((url) => url.endsWith('.webp'))).size).toBe(116);
  expect(errors).toEqual([]);
});

test('Open source and follow the README link back in a clean browser', async ({ page, baseURL }) => {
  test.skip(!process.env.DEMO_URL, 'Public deployment only');
  await page.goto('./');
  const popup = page.waitForEvent('popup');
  await page.locator('#source').click();
  const repo = await popup;
  await repo.waitForLoadState('domcontentloaded');
  await expect(repo).toHaveURL(source);
  await expect(repo.locator('article').first()).toBeVisible();
  const demo = repo.locator('article a[href="' + baseURL + '"]').first();
  await expect(demo).toBeVisible();
  const target = await demo.getAttribute('target');
  if (target === '_blank') {
    const result = repo.waitForEvent('popup');
    await demo.click();
    await expect((await result).locator('#focus')).toBeVisible();
  } else {
    await demo.click();
    await expect(repo.locator('#focus')).toBeVisible();
  }
});
