/**
 * Bundle the production build into ONE self-contained HTML file.
 *
 * Used to publish a hosted preview of the showcase before the Vercel domain
 * exists. Everything — CSS, JS, fonts, images, QR codes, and the paper PDF —
 * is inlined as a data: URI, so the page has zero external requests.
 */
import fs from 'node:fs';
import path from 'node:path';

const DIST = 'dist';
const OUT = process.argv[2] || 'artifact/adaptivescan-showcase.html';

const MIME = {
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml', '.webp': 'image/webp', '.gif': 'image/gif',
  '.woff2': 'font/woff2', '.woff': 'font/woff', '.pdf': 'application/pdf',
};

const dataUri = (rel) => {
  const file = path.join(DIST, rel.replace(/^\//, '').split('?')[0]);
  if (!fs.existsSync(file)) return null;
  const mime = MIME[path.extname(file).toLowerCase()];
  if (!mime) return null;
  return `data:${mime};base64,${fs.readFileSync(file).toString('base64')}`;
};

/** Replace every /path/to/asset.ext reference in `text` with its data: URI. */
function inlineAssets(text, exts) {
  const re = new RegExp(`(?<=["'(])(/(?:assets|img|qr|paper|demos|screens|team)/[^"')\\s]+?\\.(?:${exts})|/favicon\\.png)`, 'g');
  const missing = new Set();
  const out = text.replace(re, (m) => {
    const uri = dataUri(m);
    if (!uri) { missing.add(m); return m; }
    return uri;
  });
  return { out, missing: [...missing] };
}

let html = fs.readFileSync(path.join(DIST, 'index.html'), 'utf8');

/* --- 1. inline the stylesheet (fonts first, so their URLs resolve) --------- */
const cssHref = html.match(/<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"/)?.[1];
if (!cssHref) throw new Error('no stylesheet link found in dist/index.html');
let css = fs.readFileSync(path.join(DIST, cssHref.replace(/^\//, '')), 'utf8');
css = inlineAssets(css, 'woff2|woff|png|jpg|jpeg|svg').out;
html = html.replace(/<link[^>]+rel="stylesheet"[^>]+>/, () => `<style>\n${css}\n</style>`);

/* --- 2. inline the module script ------------------------------------------ */
const jsSrc = html.match(/<script[^>]+type="module"[^>]+src="([^"]+)"/)?.[1];
if (!jsSrc) throw new Error('no module script found in dist/index.html');
let js = fs.readFileSync(path.join(DIST, jsSrc.replace(/^\//, '')), 'utf8');
const jsInlined = inlineAssets(js, 'png|jpg|jpeg|svg');
js = jsInlined.out;
html = html.replace(
  /<script[^>]+type="module"[^>]+src="[^"]+"[^>]*><\/script>/,
  () => `<script type="module">\nwindow.__ADAPTIVESCAN_NO_VIDEO_PROBE__=true;\n${js}\n</script>`
);

/* --- 3. inline everything the HTML itself references ----------------------- */
const htmlInlined = inlineAssets(html, 'png|jpg|jpeg|svg');
html = htmlInlined.out;

/* --- 3b. every PDF, each inlined exactly once ------------------------------
   Six controls link to the manuscript and one to a team CV. Inlining a 1 MB
   data: URI once per link would put megabytes of duplicate base64 in the file,
   so each distinct PDF is emitted once and assigned to its links at runtime.
   This second module runs after the first, so it also catches links rendered
   by main.js. */
const pdfPaths = [...new Set(
  [...html.matchAll(/(?<=["'(])(\/[A-Za-z0-9._\/-]+?\.pdf)/g)].map((m) => m[1])
)];
if (!pdfPaths.length) throw new Error('no PDF references found in the build');

const pdfMap = {};
pdfPaths.forEach((rel, i) => {
  const uri = dataUri(rel);
  if (!uri) throw new Error(`PDF missing from dist/: ${rel}`);
  const token = `#pdf-${i}`;
  html = html.split(rel).join(token);
  pdfMap[token] = uri;
  console.log(`  inlined once: ${rel}`);
});

// The artifact viewer never grants a page download permission, so a `download`
// link would silently do nothing. In the hosted preview PDFs open in a new tab
// instead; the deployed site keeps the real download.
html = html
  .replace(/\sdownload="[^"]*\.pdf"/g, '')
  .replace(/Download PDF/g, 'Open the PDF');

const paperScript =
  `<script type="module">\n` +
  `const M=${JSON.stringify(pdfMap)};\n` +
  `for(const [k,v] of Object.entries(M)){document.querySelectorAll('a[href="'+k+'"]').forEach(a=>{a.href=v;a.target="_blank";a.rel="noopener";});}\n` +
  `</script>`;

/* --- 4. strip the document skeleton — Artifact supplies its own ------------ */
// The deployed site keeps its long, search-friendly title. The hosted preview
// is named in an artifact gallery, where a product name reads better than a
// name plus a tagline.
const title = 'AdaptiveScan';
const body = html.match(/<body>([\s\S]*?)<\/body>/)?.[1] ?? html;

// Keep <title>, the inlined <style>, and the inlined module <script>.
// Vite hoists the script into <head>, so collect it from the whole document
// rather than from <body> alone — otherwise it is silently dropped.
const styleBlock = html.match(/<style>[\s\S]*?<\/style>/)?.[0] ?? '';
const scriptBlock = html.match(/<script type="module">[\s\S]*?<\/script>/)?.[0] ?? '';
if (!scriptBlock) throw new Error('module script was not inlined');

const bodyOnly = body.replace(/<script type="module">[\s\S]*?<\/script>/, '').trim();
const outHtml = `<title>${title}</title>\n${styleBlock}\n${bodyOnly}\n${scriptBlock}\n${paperScript}\n`;

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, outHtml);

const missing = [...new Set([...jsInlined.missing, ...htmlInlined.missing])];
const kb = (fs.statSync(OUT).size / 1024 / 1024).toFixed(2);
console.log(`wrote ${OUT} — ${kb} MB`);
if (missing.length) console.log(`left as paths (not present in dist): ${missing.join(', ')}`);
if (/(?<=["'(])\/(?:assets|img|qr)\//.test(outHtml)) {
  console.warn('WARNING: some asset paths were not inlined');
}
