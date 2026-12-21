// Development screenshots of the built site, served from dist/ on 127.0.0.1 only.
//   node tools/shots.mjs <outdir> [width ...]      full pages, light and dark
//   node tools/shots.mjs --share                   writes public/share.png (1200x630) from the built hero
import { createRequire } from "node:module";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const site = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(path.resolve(site, "../../../toolkit/qa/package.json"));
const { chromium } = require("playwright");
const dist = path.join(site, "dist");
const share = process.argv[2] === "--share";
const out = path.resolve(share ? path.join(site, "public") : process.argv[2] || path.join(site, ".shots"));
const widths = process.argv.slice(3).map(Number).filter(Boolean);
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".woff": "font/woff", ".png": "image/png" };
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, "http://x").pathname).slice(1) || "index.html";
  const file = path.join(dist, rel);
  if (!file.startsWith(dist) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
  res.end(fs.readFileSync(file));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const url = `http://127.0.0.1:${server.address().port}/`;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  if (share) {
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 630 }, colorScheme: "light", reducedMotion: "reduce" });
    const page = await ctx.newPage();
    await page.goto(url, { waitUntil: "networkidle" });
    await page.waitForSelector("#app[data-ready]", { state: "attached", timeout: 15000 });
    await page.addStyleTag({ content: "header.nav{display:none} .hero{padding-top:48px!important;height:auto!important} .btn-row,.hero__fact{display:none}" });
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(out, "share.png"), clip: { x: 0, y: 0, width: 1200, height: 630 } });
    console.log("wrote", path.join(out, "share.png"));
  } else {
    for (const scheme of ["light", "dark"]) {
      for (const w of widths.length ? widths : [1440, 390]) {
        const ctx = await browser.newContext({ viewport: { width: w, height: w > 800 ? 900 : 844 }, colorScheme: scheme });
        const page = await ctx.newPage();
        const errs = [];
        page.on("pageerror", (e) => errs.push(String(e)));
        page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
        await page.goto(url, { waitUntil: "networkidle" });
        await page.waitForSelector("#app[data-ready]", { state: "attached", timeout: 15000 });
        await page.waitForTimeout(1500);
        await page.screenshot({ path: path.join(out, `${w}-${scheme}-full.png`), fullPage: true });
        const info = await page.evaluate(() => [...document.querySelectorAll("main > section, footer.closing")].map((s) => `${s.id || s.className}:${Math.round(s.getBoundingClientRect().height)}`).join(" "));
        console.log(w, scheme, "sections", info, "errors", errs.join(" | ") || "none");
        await ctx.close();
      }
    }
  }
} finally {
  await browser.close();
  server.close();
}
