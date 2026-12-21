// Section and content heights of the built page at one viewport (development aid).
//   node tools/measure.mjs [width] [height]
import { createRequire } from "node:module";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const site = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const require = createRequire(path.resolve(site, "../../../toolkit/qa/package.json"));
const { chromium } = require("playwright");
const dist = path.join(site, "dist");
const [w, h] = [Number(process.argv[2] || 390), Number(process.argv[3] || 844)];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".png": "image/png" };
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, "http://x").pathname).slice(1) || "index.html";
  const file = path.join(dist, rel);
  if (!file.startsWith(dist) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream" });
  res.end(fs.readFileSync(file));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const page = await (await browser.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce" })).newPage();
  await page.goto(`http://127.0.0.1:${server.address().port}/`, { waitUntil: "networkidle" });
  await page.waitForSelector("#app[data-ready]", { state: "attached", timeout: 15000 });
  await page.waitForTimeout(500);
  const rows = await page.evaluate(() => [...document.querySelectorAll("main > section, body > footer")].map((s) => {
    const r = s.getBoundingClientRect();
    const kids = [...s.querySelectorAll(".wrap > *")].map((k) => k.getBoundingClientRect()).filter((k) => k.height > 0);
    const top = Math.min(...kids.map((k) => k.top)), bot = Math.max(...kids.map((k) => k.bottom));
    return { id: s.id, h: Math.round(r.height), content: Math.round(bot - top), padTop: Math.round(top - r.top), tail: Math.round(r.bottom - bot) };
  }));
  const nav = await page.evaluate(() => Math.round(document.querySelector("header.nav").getBoundingClientRect().height));
  console.log(JSON.stringify({ w, h, nav, rows }, null, 1));
} finally { await browser.close(); server.close(); }
