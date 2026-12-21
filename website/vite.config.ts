import { defineConfig, type Plugin } from "vite";

// SITE_BASE is the serving path (set at deploy). SITE_URL feeds canonical, og:url and og:image;
// its default is a proposed Pages name, not a reserved one, so rebuild with the real one if it differs.
const siteUrl = (process.env.SITE_URL ?? "https://memoryagentbench-low-budget-rerun.pages.dev/").replace(/\/?$/, "/");

function absoluteUrls(): Plugin {
  return {
    name: "absolute-urls",
    transformIndexHtml(html, ctx) {
      if (!ctx.filename.endsWith("index.html")) return html;
      return html
        .replace('<meta property="og:image" content="share.png">', `<meta property="og:image" content="${siteUrl}share.png">\n  <meta property="og:url" content="${siteUrl}">\n  <link rel="canonical" href="${siteUrl}">`);
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "robots.txt", source: "User-agent: *\nDisallow: /\n" });
    },
  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [absoluteUrls()],
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});
