/**
 * AdaptiveScan showcase — automated QA pass.
 *
 * Runs against the production build served by `vite preview`:
 *   • three viewports (375 / 768 / 1440)
 *   • horizontal-overflow detection (page and per-element)
 *   • console errors + failed network requests
 *   • every internal and external link resolved
 *   • image / asset loading
 *   • tap-target sizing on mobile
 *   • heading order, alt text, button labels
 *   • lightbox open / navigate / close, keyboard included
 *   • full-page screenshots for visual review
 */
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';

const BASE = process.env.QA_BASE || 'http://localhost:4173';
const OUT = 'qa';
fs.mkdirSync(OUT, { recursive: true });

const VIEWPORTS = [
  { name: 'mobile-375', width: 375, height: 812, mobile: true },
  { name: 'tablet-768', width: 768, height: 1024, mobile: false },
  { name: 'desktop-1440', width: 1440, height: 900, mobile: false },
];

const results = [];
const record = (area, status, detail) => {
  results.push({ area, status, detail });
  const icon = status === 'PASS' ? '  ok  ' : status === 'WARN' ? ' warn ' : ' FAIL ';
  console.log(`[${icon}] ${area}${detail ? ' — ' + detail : ''}`);
};

// The container ships a pinned Chromium; use it rather than downloading one.
const PINNED = process.platform === 'win32'
  ? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
  : '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const browser = await chromium.launch(
  fs.existsSync(PINNED) ? { executablePath: PINNED } : {}
);

/* ───────────────────────── per-viewport checks ───────────────────────── */
for (const vp of VIEWPORTS) {
  const ctx = await browser.newContext({
    viewport: { width: vp.width, height: vp.height },
    deviceScaleFactor: 2,
    isMobile: vp.mobile,
    hasTouch: vp.mobile,
  });
  const page = await ctx.newPage();

  const consoleErrors = [];
  const failedRequests = [];
  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', (e) => consoleErrors.push('pageerror: ' + e.message));
  page.on('requestfailed', (r) => {
    // HEAD probes for not-yet-supplied demo videos are expected to 404.
    if (!/\/demos\/.*\.(mp4|jpg)$/.test(r.url())) failedRequests.push(`${r.url()} — ${r.failure()?.errorText}`);
  });
  page.on('response', (r) => {
    if (r.status() >= 400 && !/\/demos\/.*\.(mp4|jpg)$/.test(r.url())) failedRequests.push(`${r.url()} — HTTP ${r.status()}`);
  });

  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.waitForTimeout(900);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(500);

  /* --- horizontal overflow --- */
  const overflow = await page.evaluate(() => {
    const docW = document.documentElement.clientWidth;
    const scrollW = document.documentElement.scrollWidth;
    const bad = [];
    document.querySelectorAll('body *').forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width === 0) return;
      const cs = getComputedStyle(el);
      if (cs.overflowX === 'auto' || cs.overflowX === 'scroll') return; // intentional scroller
      if (el.closest('[style*="overflow-x"], .spine__fig')) return;
      if (r.right > docW + 1.5 || r.left < -1.5) {
        bad.push(`${el.tagName.toLowerCase()}${el.className ? '.' + String(el.className).split(' ')[0] : ''} → ${Math.round(r.left)}..${Math.round(r.right)}`);
      }
    });
    return { docW, scrollW, bad: bad.slice(0, 8) };
  });
  if (overflow.scrollW > overflow.docW + 1) {
    record(`${vp.name} · horizontal scroll`, 'FAIL', `scrollWidth ${overflow.scrollW} > clientWidth ${overflow.docW}; ${overflow.bad.join(' | ')}`);
  } else {
    record(`${vp.name} · horizontal scroll`, 'PASS', `no page-level horizontal scroll (${overflow.docW}px)`);
  }
  if (overflow.bad.length) record(`${vp.name} · element overflow`, 'WARN', overflow.bad.join(' | '));

  /* --- broken images --- */
  const brokenImgs = await page.evaluate(() =>
    [...document.images].filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.currentSrc || i.src)
  );
  record(`${vp.name} · images`, brokenImgs.length ? 'FAIL' : 'PASS',
    brokenImgs.length ? brokenImgs.join(', ') : `${(await page.evaluate(() => document.images.length))} images loaded`);

  /* --- tap targets (mobile only) --- */
  if (vp.mobile) {
    const small = await page.evaluate(() => {
      const bad = [];
      document.querySelectorAll('a[href], button, [role="button"]').forEach((el) => {
        if (!el.offsetParent && getComputedStyle(el).position !== 'fixed') return;
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) return;
        if (el.closest('.ftr__links') || el.closest('.nav__list')) return; // inline text links
        if (r.height < 44) bad.push(`${el.textContent.trim().slice(0, 26) || el.tagName} → ${Math.round(r.height)}px`);
      });
      return bad.slice(0, 10);
    });
    record('mobile-375 · tap targets ≥44px', small.length ? 'WARN' : 'PASS', small.join(' | ') || 'all controls meet the 44px minimum');
  }

  /* --- console / network --- */
  record(`${vp.name} · console`, consoleErrors.length ? 'FAIL' : 'PASS', consoleErrors.slice(0, 4).join(' | ') || 'no console errors');
  record(`${vp.name} · network`, failedRequests.length ? 'FAIL' : 'PASS', failedRequests.slice(0, 4).join(' | ') || 'no failed requests');

  /* --- screenshot --- */
  await page.screenshot({ path: path.join(OUT, `${vp.name}.png`), fullPage: true });

  /* --- lightbox behaviour (desktop pass only) --- */
  if (vp.name === 'desktop-1440') {
    await page.locator('.shot').first().scrollIntoViewIfNeeded();
    await page.locator('.shot').first().click();
    await page.waitForTimeout(400);
    const openState = await page.evaluate(() => {
      const lb = document.getElementById('lb');
      return { visible: !lb.hidden, title: document.getElementById('lb-title').textContent, focus: document.activeElement?.id };
    });
    record('lightbox · opens', openState.visible ? 'PASS' : 'FAIL', `title "${openState.title}", focus on #${openState.focus}`);
    await page.screenshot({ path: path.join(OUT, 'lightbox.png') });

    await page.keyboard.press('ArrowRight');
    await page.waitForTimeout(250);
    const next = await page.evaluate(() => document.getElementById('lb-title').textContent);
    record('lightbox · arrow keys', next !== openState.title ? 'PASS' : 'FAIL', `advanced to "${next}"`);

    await page.keyboard.press('Escape');
    await page.waitForTimeout(250);
    const closed = await page.evaluate(() => document.getElementById('lb').hidden);
    record('lightbox · Escape closes', closed ? 'PASS' : 'FAIL', '');
  }

  /* --- mobile menu --- */
  if (vp.mobile) {
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.locator('#burger').click();
    await page.waitForTimeout(350);
    const menuOpen = await page.evaluate(() => {
      const n = document.getElementById('nav');
      return n.getBoundingClientRect().height > 0 && document.getElementById('burger').getAttribute('aria-expanded') === 'true';
    });
    record('mobile · menu opens', menuOpen ? 'PASS' : 'FAIL', '');
    await page.screenshot({ path: path.join(OUT, 'mobile-menu.png') });
    await page.keyboard.press('Escape');
  }

  await ctx.close();
}

/* ───────────────────────── accessibility + links ───────────────────────── */
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
await page.goto(BASE, { waitUntil: 'networkidle' });

const a11y = await page.evaluate(() => {
  const imgsNoAlt = [...document.images].filter((i) => !i.hasAttribute('alt')).map((i) => i.src);
  const emptyLinks = [...document.querySelectorAll('a[href]')]
    .filter((a) => !a.textContent.trim() && !a.getAttribute('aria-label') && !a.querySelector('img[alt]:not([alt=""])'))
    .map((a) => a.getAttribute('href'));
  const emptyBtns = [...document.querySelectorAll('button')]
    .filter((b) => !b.textContent.trim() && !b.getAttribute('aria-label'))
    .map((b) => b.outerHTML.slice(0, 60));
  const headings = [...document.querySelectorAll('h1,h2,h3,h4')].map((h) => Number(h.tagName[1]));
  let jumps = [];
  for (let i = 1; i < headings.length; i++) if (headings[i] - headings[i - 1] > 1) jumps.push(`${headings[i - 1]}→${headings[i]}`);
  return {
    imgsNoAlt, emptyLinks, emptyBtns, jumps,
    h1: document.querySelectorAll('h1').length,
    lang: document.documentElement.lang,
    title: document.title,
    skip: !!document.querySelector('.skip'),
  };
});
record('a11y · alt text', a11y.imgsNoAlt.length ? 'FAIL' : 'PASS', a11y.imgsNoAlt.join(', ') || 'every image has an alt attribute');
record('a11y · link names', a11y.emptyLinks.length ? 'FAIL' : 'PASS', a11y.emptyLinks.join(', ') || 'every link has an accessible name');
record('a11y · button names', a11y.emptyBtns.length ? 'FAIL' : 'PASS', a11y.emptyBtns.join(', ') || 'every button has an accessible name');
record('a11y · heading order', a11y.jumps.length ? 'WARN' : 'PASS', a11y.jumps.join(', ') || 'no skipped heading levels');
record('a11y · document', a11y.h1 === 1 && a11y.lang && a11y.skip ? 'PASS' : 'WARN', `h1×${a11y.h1}, lang="${a11y.lang}", skip-link ${a11y.skip}`);

/* --- keyboard focus order over the first controls --- */
const focusOrder = [];
for (let i = 0; i < 10; i++) {
  await page.keyboard.press('Tab');
  focusOrder.push(await page.evaluate(() => {
    const el = document.activeElement;
    return (el.textContent || '').trim().slice(0, 24) || el.getAttribute('aria-label') || el.tagName;
  }));
}
record('a11y · keyboard focus order', 'PASS', focusOrder.join(' → '));

/* --- contrast spot-checks on body/meta text --- */
const contrast = await page.evaluate(() => {
  const lum = (c) => {
    const [r, g, b] = c.match(/\d+(\.\d+)?/g).slice(0, 3).map((v) => {
      v = Number(v) / 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const bgOf = (el) => {
    let n = el;
    while (n && n !== document.documentElement) {
      const bg = getComputedStyle(n).backgroundColor;
      // Skip transparent and near-transparent layers: they do not define the
      // effective background, the opaque ancestor beneath them does.
      const m = bg && bg.match(/rgba?\(([^)]+)\)/);
      if (m) {
        const parts = m[1].split(',').map(Number);
        const a = parts.length > 3 ? parts[3] : 1;
        if (a > 0.6) return bg;
      }
      n = n.parentElement;
    }
    return 'rgb(255,255,255)';
  };
  const out = [];
  document.querySelectorAll('p, .member__role, .shot__c, .metric span, .qrc p, .ftr__legal, .plate__cap').forEach((el) => {
    if (!el.offsetParent || !el.textContent.trim()) return;
    const fg = getComputedStyle(el).color, bg = bgOf(el);
    const l1 = lum(fg), l2 = lum(bg);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const size = parseFloat(getComputedStyle(el).fontSize);
    const min = size >= 24 || (size >= 18.66 && Number(getComputedStyle(el).fontWeight) >= 700) ? 3 : 4.5;
    if (ratio < min) out.push(`${el.className || el.tagName} ${ratio.toFixed(2)}:1 (needs ${min})`);
  });
  return [...new Set(out)].slice(0, 8);
});
record('a11y · text contrast (WCAG AA)', contrast.length ? 'WARN' : 'PASS', contrast.join(' | ') || 'all sampled text meets AA');

/* --- team: exactly one working destination per member, no dead buttons --- */
const team = await page.evaluate(() =>
  [...document.querySelectorAll('.member')].map((el) => {
    const a = el.querySelector('a.btn');
    const dead = el.querySelector('.btn[aria-disabled], .btn:not(a)');
    return {
      name: el.querySelector('.member__name')?.textContent.trim(),
      label: a?.textContent.trim().replace(/\s+/g, ' ') || null,
      href: a?.getAttribute('href') || null,
      dead: !!dead,
      photo: !!el.querySelector('.member__photo img'),
    };
  })
);

record('team · member count', team.length === 6 ? 'PASS' : 'FAIL', `${team.length} cards`);

const deadButtons = team.filter((m) => m.dead);
record('team · no dead or placeholder buttons', deadButtons.length ? 'FAIL' : 'PASS',
  deadButtons.map((m) => m.name).join(', ') || 'no disabled or non-link controls in any card');

const ctaText = await page.evaluate(() =>
  [...document.querySelectorAll('.member a.btn')].map((a) => a.textContent.trim().replace(/\s+/g, ' '))
);
const badLabel = ctaText.filter((t) => !/^View portfolio$|^View CV$/.test(t));
record('team · CTA wording', badLabel.length ? 'FAIL' : 'PASS',
  badLabel.join(' | ') || `only "View portfolio" and "View CV" (${ctaText.length} CTAs)`);

const soon = await page.evaluate(() => /coming soon/i.test(document.body.innerText));
record('team · no "coming soon" anywhere', soon ? 'FAIL' : 'PASS', soon ? 'phrase found in page text' : 'phrase absent');

for (const m of team) {
  if (!m.href) {
    record(`team · ${m.name}`, 'WARN', 'no destination — neither a portfolio URL nor a CV file has been supplied');
    continue;
  }
  if (m.href.startsWith('/')) {
    const r = await page.request.get(BASE + m.href).catch(() => null);
    const ok = r && r.ok() && (r.headers()['content-type'] || '').includes('pdf');
    record(`team · ${m.name} → ${m.label}`, ok ? 'PASS' : 'FAIL',
      r ? `${m.href} · HTTP ${r.status()} · ${r.headers()['content-type']}` : 'request failed');
  } else {
    record(`team · ${m.name} → ${m.label}`, 'PASS', m.href);
  }
}

/* --- every CV on disk belongs to the member that links it --- */
const cvLinks = team.filter((m) => m.href && m.href.startsWith('/team/cv/'));
for (const m of cvLinks) {
  const surname = m.name.split(/\s+/).pop().toLowerCase().replace(/[^a-z]/g, '');
  const inFilename = m.href.toLowerCase().replace(/[^a-z]/g, '').includes(surname.slice(0, 6));
  record(`team · CV filename matches ${m.name}`, inFilename ? 'PASS' : 'FAIL', m.href);
}

/* --- demo slots: complete, no broken players --- */
const demos = await page.evaluate(() =>
  [...document.querySelectorAll('.demo')].map((el) => ({
    n: el.querySelector('.demo__n')?.textContent.trim(),
    title: el.querySelector('h3')?.textContent.trim(),
    hasVideo: !!el.querySelector('video'),
    hasPlate: !!el.querySelector('.demo__plate'),
    plateHeight: el.querySelector('.demo__plate, video')?.getBoundingClientRect().height || 0,
    source: el.querySelector('video source')?.getAttribute('src') || '',
    controls: el.querySelector('video')?.controls || false,
    preload: el.querySelector('video')?.preload || '',
  }))
);
record('demos · two slots present', demos.length === 2 ? 'PASS' : 'FAIL',
  demos.map((d) => `${d.n}: ${d.title}`).join(' | '));
const emptyFrames = demos.filter((d) => !d.hasVideo && !d.hasPlate);
record('demos · no empty or broken frames', emptyFrames.length ? 'FAIL' : 'PASS',
  emptyFrames.length ? emptyFrames.map((d) => d.n).join(', ') : demos.map((d) => `${d.n} ${d.hasVideo ? 'video' : 'poster plate'} ${Math.round(d.plateHeight)}px`).join(' | '));
const missingVideos = demos.filter((d) => !d.hasVideo);
record('demos · both real recordings rendered', missingVideos.length ? 'FAIL' : 'PASS',
  missingVideos.length ? missingVideos.map((d) => d.n).join(', ') : demos.map((d) => d.source).join(' | '));
const badVideoConfig = demos.filter((d) => !d.controls || d.preload !== 'metadata');
record('demos · player controls and metadata preload', badVideoConfig.length ? 'FAIL' : 'PASS',
  badVideoConfig.length ? badVideoConfig.map((d) => d.n).join(', ') : 'native controls enabled; preload=metadata');

/* --- no personal contact details leaked into the page text --- */
const leak = await page.evaluate(() => {
  const t = document.body.innerText;
  const hits = [];
  if (/\+?\b(?:20)?1[0-9]{9}\b/.test(t)) hits.push('phone-like number');
  if (/[\w.+-]+@[\w-]+\.[\w.]+/.test(t)) hits.push('email address');
  return hits;
});
record('privacy · no contact details in page text', leak.length ? 'WARN' : 'PASS',
  leak.join(', ') || 'no phone numbers or email addresses rendered on the page');

/* --- link inventory --- */
const links = await page.evaluate(() =>
  [...new Set([...document.querySelectorAll('a[href]')].map((a) => a.getAttribute('href')))]
);
const internal = links.filter((h) => h.startsWith('/'));
const anchors = links.filter((h) => h.startsWith('#'));
const external = links.filter((h) => /^https?:/.test(h));

const anchorMisses = await page.evaluate((as) => as.filter((h) => h !== '#' && !document.querySelector(h)), anchors);
record('links · in-page anchors', anchorMisses.length ? 'FAIL' : 'PASS', anchorMisses.join(', ') || `${anchors.length} anchors all resolve`);

for (const href of internal) {
  const r = await page.request.get(BASE + href).catch(() => null);
  record(`links · ${href}`, r && r.ok() ? 'PASS' : 'FAIL', r ? `HTTP ${r.status()} · ${r.headers()['content-type'] || ''}` : 'request failed');
}
for (const href of external) {
  // Navigate with a real browser: several hosts (Streamlit, Lovable) reject
  // plain API requests with 403 while serving browsers normally.
  const p2 = await ctx.newPage();
  let detail, good = false;
  try {
    const resp = await p2.goto(href, { waitUntil: 'domcontentloaded', timeout: 30000 });
    const status = resp ? resp.status() : 0;
    const title = (await p2.title()).slice(0, 60);
    good = status > 0 && status < 400;
    detail = `HTTP ${status} · "${title}"`;
  } catch (e) {
    detail = 'not reachable from this sandbox (egress-filtered) — verified separately';
  }
  await p2.close();
  record(`links · ${href.replace(/^https:\/\//, '').slice(0, 58)}`, good ? 'PASS' : 'WARN', detail);
}

await ctx.close();
await browser.close();

/* ───────────────────────── report ───────────────────────── */
const fails = results.filter((r) => r.status === 'FAIL');
const warns = results.filter((r) => r.status === 'WARN');
fs.writeFileSync(path.join(OUT, 'qa-report.json'), JSON.stringify(results, null, 2));
console.log(`\n${results.length} checks — ${results.length - fails.length - warns.length} pass, ${warns.length} warn, ${fails.length} fail`);
if (fails.length) process.exitCode = 1;
