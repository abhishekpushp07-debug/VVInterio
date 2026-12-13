// Cycle 10b: robots.txt, sitemap.xml and Open Graph HTML for link-preview bots are served by the public API.
const { createProxyMiddleware } = require("http-proxy-middleware");

const BOT = /bot|crawl|spider|facebookexternalhit|whatsapp|slack|twitter|linkedin|telegram|discord|preview/i;
const PUBLIC = /^\/($|homes|portfolio|process|visit|inspiration|films|privacy|terms|price-calculator)/;

module.exports = function setup(app) {
  const target = process.env.REACT_APP_BACKEND_URL;
  if (!target) return;
  const proxy = (rewrite) => createProxyMiddleware({ target, changeOrigin: true, pathRewrite: rewrite, headers: { "x-forwarded-host": "" } });
  app.use("/robots.txt", proxy(() => "/api/public/robots.txt"));
  app.use("/sitemap.xml", proxy(() => "/api/public/sitemap.xml"));
  const og = proxy((path) => `/api/public/og?path=${encodeURIComponent(path.split("?")[0])}`);
  app.use((req, res, next) => (req.method === "GET" && BOT.test(req.headers["user-agent"] || "") && PUBLIC.test(req.path) ? og(req, res, next) : next()));
};
