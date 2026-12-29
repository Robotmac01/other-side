// The site on Cloudflare. File checks need LibreOffice, so they are passed to the Sprite at ENGINE_URL.
// Without it the sample still works, drawn from the text positions of a real check (cloudflare/pages.py).
import app from "./app.txt";
import css from "./css.txt";
import data from "./data.txt";

const { pages, report } = JSON.parse(data);
const CDN = "https://cdn.jsdelivr.net/npm/";
const LIB = { preact: "dist/preact.mjs", "preact/compat": "compat/dist/compat.mjs", "preact/hooks": "hooks/dist/hooks.mjs", "preact/jsx-runtime": "jsx-runtime/dist/jsxRuntime.mjs" };
const FACES = [["Schibsted Grotesk", 600], ["Schibsted Grotesk", 700], ["Inter", 400], ["Inter", 600]];
const JOB = "sample-cv-result";
const slug = (n) => n.toLowerCase().replace(/ /g, "-");
const file = (n, w) => `@fontsource/${slug(n)}@5/files/${slug(n)}-latin-${w}-normal.woff2`;
const SAFE = { "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY" };

const icon = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28"><rect width="17" height="22" rx="4" fill="#8f89fa"/><rect x="11" y="6" width="17" height="22" rx="4" fill="#ff3e17"/></svg>';
const imports = JSON.stringify({ imports: Object.fromEntries(Object.keys(LIB).map((k) => [k, `/lib/${k}.js`])) });
const faces = FACES.map(([n, w]) => `@font-face{font-family:"${n}";font-weight:${w};font-display:swap;src:url(/font/${slug(n)}-${w}.woff2) format("woff2")}`).join("");
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Other Side: see your file the way they will</title><meta name="description" content="See your file on their computer before you send it."><meta name="theme-color" content="#232427"><link rel="icon" href="/icon.svg" type="image/svg+xml"><style>${faces}${css}</style><script type="importmap">${imports}</script></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>`;

const send = (body, type, cache = "no-cache", status = 200) => new Response(body, { status, headers: { ...SAFE, "Content-Type": type, "Cache-Control": cache } });
const json = (body, status = 200) => send(JSON.stringify(body), "application/json", "no-store", status);

async function pull(path, tries = 0) {
  try {
    const r = await fetch(CDN + path, { cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": 2592000, "400-599": 0 } } });
    if (!r.ok) throw new Error(`${path} ${r.status}`);
    return await r.arrayBuffer();
  } catch (e) {
    if (tries > 3) throw e;
    await new Promise((done) => setTimeout(done, 150 * (tries + 1)));
    return pull(path, tries + 1);
  }
}
const base64 = (buf) => { let s = ""; for (const b of new Uint8Array(buf)) s += String.fromCharCode(b); return btoa(s); };
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/ /g, "&#160;");
const grey = (c) => { const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)); const v = Math.round(0.299 * r + 0.587 * g + 0.114 * b); return `rgb(${v},${v},${v})`; };

async function sheet(side, n, print) {
  const lines = pages[side === "theirs" ? "theirs" : "yours"][n - 1];
  if (!lines) return null;
  const font = side === "theirs" ? "Arimo" : "Josefin Sans";
  const rise = side === "theirs" ? 0.83 : 0.72;
  const both = await Promise.all([400, 700].map((w) => pull(file(font, w))));
  const style = both.map((b, i) => `@font-face{font-family:F;font-weight:${i ? 700 : 400};src:url(data:font/woff2;base64,${base64(b)})}`).join("");
  const text = lines.map(([t, x, y, w, h, size, c, bold]) => `<text x="${x}" y="${(y + h * rise).toFixed(1)}" font-size="${size}" textLength="${w}" fill="${print ? grey(c) : c}"${bold ? ' font-weight="700"' : ""}>${esc(t)}</text>`).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 595 842" width="910" height="1287" xml:space="preserve"><style>${style}text{font-family:F}</style><rect width="595" height="842" fill="#fff"/>${text}</svg>`;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), path = url.pathname;
    if (path.startsWith("/api/") && env.ENGINE_URL && !path.startsWith(`/api/check/${JOB}`)) {
      const pass = new Request(env.ENGINE_URL + path + url.search, request);
      pass.headers.set("X-Visitor", request.headers.get("CF-Connecting-IP") || "unknown");
      try {
        const got = await fetch(pass), kind = got.headers.get("Content-Type") || "";
        if (kind.includes("json") || (got.status < 400 && !kind.includes("html"))) return got;
      } catch {}
      // The Sprite is not answering. The sample still works, from a saved result of a real check.
      if (path !== "/api/sample/cv" && path !== "/api/status") return json({ error: "The other computer is not answering. Try the sample CV." }, 503);
    }
    if (path === "/api/status") return json({ ok: true, engine: false, box: { connected: false } });
    if (path === "/api/sample/cv" && request.method === "POST") return json({ id: JOB }, 202);
    if (path === `/api/check/${JOB}`) return json({ state: "done", name: report.name, report });
    const pic = path.match(/^(?:\/preview|\/api\/check\/sample-cv-result)\/(yours|theirs|fixed)\/(\d)(-print)?\.webp$/);
    if (pic) {
      const svg = await sheet(pic[1], Number(pic[2]), pic[3]);
      return svg ? send(svg, "image/svg+xml", "public, max-age=86400") : json({ error: "Not found." }, 404);
    }
    if (path.startsWith("/api/check/") && request.method === "GET") return json({ error: "This check has been deleted." }, 404);
    if (path.startsWith("/api/")) return json({ error: "File checks are not open yet. Try the sample." }, 503);
    const lib = path.match(/^\/lib\/(.+)\.js$/)?.[1];
    if (lib && LIB[lib]) return send(await pull(`preact@11.3.0/${LIB[lib]}`), "text/javascript", "public, max-age=2592000");
    const face = FACES.find(([n, w]) => path === `/font/${slug(n)}-${w}.woff2`);
    if (face) return send(await pull(file(...face)), "font/woff2", "public, max-age=2592000");
    if (path === "/app.js") return send(app, "text/javascript");
    if (path === "/icon.svg") return send(icon, "image/svg+xml", "public, max-age=86400");
    if (/\.\w+$/.test(path)) return send("Not found", "text/plain", "no-store", 404);
    return send(html, "text/html; charset=utf-8");
  },
};
