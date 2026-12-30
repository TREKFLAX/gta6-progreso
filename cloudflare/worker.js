// Página de TREKFLAX GTAHUB. Los archivos viven en la rama «gtahub» de GitHub; aquí solo se sirven.
const RAMA = 'https://raw.githubusercontent.com/TREKFLAX/gta6-progreso/gtahub/';
const TIPOS = { html: 'text/html; charset=utf-8', json: 'application/json; charset=utf-8', webp: 'image/webp', jpg: 'image/jpeg', woff2: 'font/woff2', txt: 'text/plain; charset=utf-8' };
const SEGURO = {
  'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'strict-origin-when-cross-origin', 'X-Robots-Tag': 'noindex', 'X-Frame-Options': 'DENY',
  'Content-Security-Policy': "default-src 'none'; img-src 'self' data:; font-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
};
const responde = (cuerpo, tipo, segundos, mas = {}, status = 200) => new Response(cuerpo, { status, headers: { ...SEGURO, 'Content-Type': tipo, 'Cache-Control': `public, max-age=${segundos}`, ...mas } });

async function crea(ruta) {
  if (ruta === '/api/gente') {
    const r = await fetch('https://gtahub.gg/api/landing', { headers: { 'User-Agent': 'TREKFLAX-GTAHUB-web/1.0' } });
    if (!r.ok) return responde('{}', TIPOS.json, 30, {}, 502);
    const d = await r.json(), o = {};
    for (const k of ['connected', 'orion', 'andromeda', 'pegasus']) { if (!Number.isInteger(d[k])) return responde('{}', TIPOS.json, 30, {}, 502); o[k] = d[k]; }
    return responde(JSON.stringify(o), TIPOS.json, 60);
  }
  if (ruta === '/descargar') {
    const r = await fetch(RAMA + 'TREKFLAX-GTAHUB.zip');
    if (!r.ok) return responde('La descarga no está disponible ahora. Prueba en unos minutos.', TIPOS.txt, 0, {}, 502);
    return responde(r.body, 'application/zip', 300, { 'Content-Disposition': 'attachment; filename="TREKFLAX-GTAHUB.zip"', ...(r.headers.get('Content-Length') && !r.headers.get('Content-Encoding') ? { 'Content-Length': r.headers.get('Content-Length') } : {}) });
  }
  const f = ruta === '/' ? 'index.html' : /^\/(version\.json|img\/[a-z-]+\.(?:webp|jpg)|fuentes\/[A-Za-z]+\.(?:woff2|txt))$/.exec(ruta)?.[1];
  if (f) {
    const r = await fetch(RAMA + 'web/' + f), ext = f.split('.').pop();
    if (r.ok) return responde(r.body, TIPOS[ext], ext === 'html' || ext === 'json' ? 120 : 3600);
    if (r.status !== 404) return responde('La página no está disponible ahora. Prueba en unos minutos.', TIPOS.txt, 0, {}, 502);
  }
  return responde('<!doctype html><html lang="es"><meta charset="utf-8"><title>No existe</title><body style="background:#10143a;color:#fff;font:20px sans-serif;padding:60px">Esta página no existe. <a style="color:#fc0" href="/">Ir al inicio</a>', TIPOS.html, 60, {}, 404);
}

export default {
  async fetch(peticion, env, ctx) {
    if (peticion.method !== 'GET' && peticion.method !== 'HEAD') return new Response('Método no permitido', { status: 405, headers: { ...SEGURO, Allow: 'GET, HEAD' } });
    const u = new URL(peticion.url), ruta = u.pathname.length > 1 ? u.pathname.replace(/\/$/, '') : '/', clave = new Request(u.origin + ruta), cache = caches.default;
    let r = await cache.match(clave);
    if (!r) {
      try { r = await crea(ruta); } catch { r = responde('Algo ha fallado. Prueba en unos minutos.', TIPOS.txt, 0, {}, 502); }
      if (r.status === 200 && r.body) { const c = r.clone(); ctx.waitUntil(cache.put(clave, c)); }
    }
    return peticion.method === 'HEAD' ? new Response(null, r) : r;
  },
};
