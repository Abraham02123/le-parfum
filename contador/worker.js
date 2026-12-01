// Contador propio de la tienda (1-dic, pedido del dueño: «crear algo y guardar la info de cada interacción y yo pueda
// visualizarlo»). Corre gratis en Cloudflare Workers y guarda en Cloudflare D1 (una base de datos SQLite).
//
//   POST /e        la tienda manda una cosa que hizo un visitante (contar.js). Se le añade ciudad, dispositivo y
//                  navegador, y se guarda. No pide clave: cualquiera puede mandar, pero solo se aceptan los tipos
//                  conocidos y textos cortos.
//   GET  /resumen  devuelve las filas de un rango de fechas a estadisticas.html. SOLO con la clave de GitHub de los
//                  dueños (la misma de pedidos y costos): se comprueba preguntándole a GitHub si esa clave puede ver el
//                  repositorio privado de pedidos. La clave no se guarda en ningún lado; solo su huella, 10 minutos.
//   POST /limpiar  borra las filas de prueba (visitante que empieza con «PRUEBA»). También con la clave.
//
// Publicar: ver LEEME.md §Estadísticas.

const REPO_PRIVADO = 'Abraham02123/le-parfum-pedidos';
const TIPOS = new Set(['visita', 'ficha', 'busqueda', 'filtro', 'carrito', 'abrir_carrito', 'ir_pagar', 'pedido',
  'pedido_enviado', 'quiz', 'favorito', 'compartir', 'contacto']);
const MAX_FILAS = 100000;
const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Authorization, Content-Type', 'Access-Control-Max-Age': '86400' };
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...CORS, 'Content-Type': 'application/json' } });
const corto = (s, n) => (s == null ? null : String(s).slice(0, n));

// ── Qué aparato y qué navegador, leído del «user agent» (el texto con el que el navegador se presenta) ────────────
function aparato(ua) {
  const dispositivo = /iPad|Tablet/i.test(ua) ? 'Tableta' : /iPhone/i.test(ua) ? 'iPhone'
    : /Android/i.test(ua) ? (/Mobile/i.test(ua) ? 'Android' : 'Tableta') : /Windows|Macintosh|Linux|CrOS/i.test(ua) ? 'Computadora' : 'Otro';
  const navegador = /Instagram/i.test(ua) ? 'Instagram (dentro de la app)' : /FBAN|FBAV|FB_IAB/i.test(ua) ? 'Facebook (dentro de la app)'
    : /TikTok|BytedanceWebview/i.test(ua) ? 'TikTok (dentro de la app)' : /Edg\//.test(ua) ? 'Edge' : /OPR\/|Opera/.test(ua) ? 'Opera'
    : /SamsungBrowser/.test(ua) ? 'Samsung' : /CriOS|Chrome\//.test(ua) ? 'Chrome' : /FxiOS|Firefox\//.test(ua) ? 'Firefox'
    : /Safari\//.test(ua) ? 'Safari' : 'Otro';
  return { dispositivo, navegador };
}

// De dónde llegó la persona: la etiqueta utm_source del enlace si la trae, si no la app o la página anterior.
function origenDe(utm, ref, ua, host) {
  if (utm) return corto(utm, 40);
  if (/Instagram/i.test(ua)) return 'Instagram';
  if (/FBAN|FBAV|FB_IAB/i.test(ua)) return 'Facebook';
  if (/TikTok|BytedanceWebview/i.test(ua)) return 'TikTok';
  let h = ''; try { h = ref ? new URL(ref).hostname.replace(/^www\.|^l\.|^lm\.|^m\./, '') : ''; } catch { h = ''; }
  if (!h) return 'Directo / WhatsApp';
  if (host && h === host) return 'Misma tienda';
  if (/instagram/.test(h)) return 'Instagram';
  if (/facebook|fb\.com/.test(h)) return 'Facebook';
  if (/google/.test(h)) return 'Google';
  if (/bing|duckduckgo|yahoo/.test(h)) return 'Otro buscador';
  if (/whatsapp|wa\.me/.test(h)) return 'WhatsApp';
  if (/tiktok/.test(h)) return 'TikTok';
  return corto(h, 40);
}

const ROBOT = /bot|crawl|spider|slurp|headless|lighthouse|preview|facebookexternalhit|WhatsApp\/|python|curl|wget/i;

async function recibir(request, env) {
  const texto = await request.text();
  if (texto.length > 4000) return new Response(null, { status: 413, headers: CORS });
  let e; try { e = JSON.parse(texto); } catch { return new Response(null, { status: 400, headers: CORS }); }
  if (!e || !TIPOS.has(e.t)) return new Response(null, { status: 400, headers: CORS });
  const ua = request.headers.get('User-Agent') || '';
  if (ROBOT.test(ua)) return new Response(null, { status: 204, headers: CORS });
  const cf = request.cf || {};
  const { dispositivo, navegador } = aparato(ua);
  let host = ''; try { host = new URL(request.headers.get('Origin') || e.p || '').hostname.replace(/^www\./, ''); } catch { host = ''; }
  const valor = Number.isFinite(+e.n) && e.n !== null && e.n !== '' ? +e.n : null;
  await env.DB.prepare(`INSERT INTO eventos (ts, visitante, sesion, tipo, dato, extra, valor, pagina, origen, ciudad, region, pais,
      dispositivo, navegador, pantalla, idioma) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`)
    .bind(Date.now(), corto(e.v, 40), corto(e.s, 40), e.t, corto(e.d, 300), corto(e.x, 120), valor, corto(e.p, 200),
      e.t === 'visita' ? origenDe(e.u, e.r, ua, host) : null, corto(cf.city, 80), corto(cf.region, 80), corto(cf.country, 8),
      dispositivo, navegador, corto(e.w, 20), corto(e.l, 20))
    .run();
  return new Response(null, { status: 204, headers: CORS });
}

// ── La clave: ¿puede ver el repositorio privado de pedidos? (lo mismo que ya exige pedidos.html) ─────────────────
const vistas = new Map();   // huella de la clave → hasta cuándo vale (se borra si el Worker se reinicia; no importa)
async function autorizado(request) {
  const m = /^Bearer\s+(\S+)$/.exec(request.headers.get('Authorization') || '');
  if (!m) return false;
  const huella = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(m[1])))]
    .map((b) => b.toString(16).padStart(2, '0')).join('');
  if ((vistas.get(huella) || 0) > Date.now()) return true;
  const r = await fetch(`https://api.github.com/repos/${REPO_PRIVADO}`, {
    headers: { Authorization: `Bearer ${m[1]}`, 'User-Agent': 'le-parfum-contador', Accept: 'application/vnd.github+json' } });
  if (r.status !== 200) return false;
  vistas.set(huella, Date.now() + 10 * 60 * 1000);
  return true;
}

const COLUMNAS = ['ts', 'visitante', 'sesion', 'tipo', 'dato', 'extra', 'valor', 'pagina', 'origen', 'ciudad', 'region', 'pais',
  'dispositivo', 'navegador', 'pantalla', 'idioma'];

async function resumen(url, env) {
  const desde = +url.searchParams.get('desde') || 0, hasta = +url.searchParams.get('hasta') || Date.now() + 60000;
  const r = await env.DB.prepare(`SELECT ${COLUMNAS.join(',')} FROM eventos WHERE ts >= ? AND ts < ? ORDER BY ts LIMIT ?`)
    .bind(desde, hasta, MAX_FILAS + 1).raw();
  const total = await env.DB.prepare('SELECT COUNT(*) AS n, MIN(ts) AS primero FROM eventos').first();
  return json({ columnas: COLUMNAS, filas: r.slice(0, MAX_FILAS), cortado: r.length > MAX_FILAS, total_guardado: total.n, primero: total.primero });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
    try {
      if (request.method === 'POST' && url.pathname === '/e') return await recibir(request, env);
      if (url.pathname === '/resumen' || url.pathname === '/limpiar') {
        if (!(await autorizado(request))) return json({ error: 'clave no válida' }, 401);
        if (url.pathname === '/resumen') return await resumen(url, env);
        if (request.method === 'POST') {
          const r = await env.DB.prepare("DELETE FROM eventos WHERE visitante LIKE 'PRUEBA%'").run();
          return json({ borradas: r.meta.changes });
        }
      }
      if (url.pathname === '/') return json({ ok: true, que: 'contador de Le Parfum' });
      return json({ error: 'no existe' }, 404);
    } catch (err) {
      return json({ error: String(err && err.message || err).slice(0, 200) }, 500);
    }
  },
};
