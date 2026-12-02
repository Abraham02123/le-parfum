/* Buscar un perfume por internet desde el celular (1-dic). Lo usan pedidos.html y precios.html.
 *
 * Por qué así: el celular no puede leer Liverpool, Amazon ni Fragrantica (los navegadores bloquean que una página lea
 * otra web, y Fragrantica/Google piden ser una persona). La computadora de la tienda sí puede. Entonces:
 *   1. el celular anota «buscar X» en busquedas.json, en el repositorio PRIVADO de pedidos (con la misma clave de GitHub);
 *   2. la computadora (datos/buscar_internet.py; desde el 1-dic se queda mirando cada 8 segundos durante 4,5 de cada
 *      5 minutos) busca la ficha en Fragrantica (la encuentra con Bing), los precios en Liverpool, Sephora y Amazon
 *      México (a la vez: 5-10 s), calcula el precio sugerido con la regla de la tienda, y lo escribe ahí;
 *   3. el celular revisa cada 2 segundos y lo muestra (1-dic noche: antes 4).
 * Cada producto de tienda que se reconoce como un perfume de Fragrantica trae su ficha (f.de_oferta) y su botón para
 * agregarlo, con el nombre limpio de Fragrantica y su propio precio sugerido (f.sugerido).
 * Si alguien ya buscó lo mismo en los últimos 2 días, sale al instante.
 * Mercado Libre, Google, Walmart, Coppel, Palacio y Sephora no se dejan leer de forma automática (medido 1-dic): para
 * ellos van enlaces que abren la búsqueda ya escrita.
 */
(function () {
  'use strict';
  const C = window.TIENDA_CONFIG || {};
  const REPO = C.repoPedidos || '', RAMA = C.ramaPedidos || 'main';
  const URL_ARCHIVO = `https://api.github.com/repos/${REPO}/contents/busquedas.json`;
  const FIRMA = { name: 'Le Parfum', email: 'tienda@localhost' };
  const ESPERA_MAX = 7 * 60;   // s: la computadora suele contestar en 15-40 s; en el peor caso (justo entre dos vueltas) ~1,5 min
  const VIGENTE = 2 * 864e5;   // ms: una búsqueda de hace menos de 2 días se reutiliza (los precios cambian poco)
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
  const pesos = (n) => '$' + Math.round(n).toLocaleString('es-MX');
  const token = () => localStorage.getItem('leparfum_github_token') || '';
  const cabeceras = () => ({ Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + token(), 'X-GitHub-Api-Version': '2022-11-28' });
  const aBase64 = (s) => { const b = new TextEncoder().encode(s); let r = ''; for (let i = 0; i < b.length; i += 0x8000) r += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); return btoa(r); };
  const deBase64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(String(s).replace(/\s/g, '')), (c) => c.charCodeAt(0)));
  const dormir = (ms) => new Promise((ok) => setTimeout(ok, ms));
  function fallo(status) {
    return new Error({ 401: 'la clave de GitHub no es válida o caducó (se cambia en «Perfumes y precios»)',
      403: 'la clave no tiene permiso para guardar (en GitHub, «Contents» debe estar en «Read and write»)',
      404: 'tu clave todavía no puede abrir el archivo privado «le-parfum-pedidos»: en la página Pedidos están los pasos para marcarlo' }[status]
      || 'GitHub respondió ' + status);
  }

  async function leer() {
    const r = await fetch(URL_ARCHIVO + '?ref=' + RAMA + '&t=' + Date.now(), { headers: cabeceras(), cache: 'no-store' });
    if (r.status === 404) {
      // 404 puede ser «todavía no existe el archivo» (bien) o «la clave no ve el repositorio» (mal): se distingue
      // preguntando por el repositorio.
      const rr = await fetch(`https://api.github.com/repos/${REPO}`, { headers: cabeceras(), cache: 'no-store' });
      if (!rr.ok) throw fallo(rr.status);
      return { d: { busquedas: [] }, sha: null };
    }
    if (!r.ok) throw fallo(r.status);
    const j = await r.json();
    let d = JSON.parse(deBase64(j.content));
    if (Array.isArray(d)) d = { busquedas: d };          // archivo con otra forma: se conserva lo que traiga
    if (!d || typeof d !== 'object') d = { busquedas: [] };
    if (!Array.isArray(d.busquedas)) d.busquedas = [];
    return { d, sha: j.sha };
  }

  // Anota la búsqueda (o reutiliza una igual) y espera a que la computadora conteste. alAvanzar(texto) informa.
  async function pedir(texto, alAvanzar = () => {}) {
    if (!REPO) throw new Error('falta repoPedidos en config.js');
    if (!token()) throw new Error('hace falta la clave de GitHub (la misma de Pedidos)');
    const q = norm(texto);
    let id = null;
    for (let intento = 1; intento <= 4 && !id; intento++) {
      const { d, sha } = await leer();
      const igual = d.busquedas.filter((b) => norm(b.texto) === q).sort((a, b) => String(b.pedida).localeCompare(String(a.pedida)))[0];
      // Solo se reutiliza si es del formato de botones por producto (1-dic: «sin_ficha» lo trae desde entonces); una
      // búsqueda anterior se vuelve a hacer para que salgan los botones.
      if (igual && igual.estado === 'lista' && igual.resultado && 'sin_ficha' in igual.resultado &&
        Date.now() - Date.parse(igual.hecha || igual.pedida) < VIGENTE) return igual.resultado;
      if (igual && igual.estado === 'pendiente') { id = igual.id; break; }
      const nuevo = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), texto: texto.trim(), pedida: new Date().toISOString(), estado: 'pendiente' };
      d.busquedas.push(nuevo);
      d.busquedas = d.busquedas.sort((a, b) => String(a.pedida).localeCompare(String(b.pedida))).slice(-40);
      const cuerpo = { message: 'Buscar en internet: ' + texto.trim().slice(0, 60), content: aBase64(JSON.stringify(d, null, 1) + '\n'), branch: RAMA, committer: FIRMA, author: FIRMA };
      if (sha) cuerpo.sha = sha;
      const r = await fetch(URL_ARCHIVO, { method: 'PUT', headers: { ...cabeceras(), 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) });
      if (r.ok) { id = nuevo.id; break; }
      if (r.status !== 409 && r.status !== 422) throw fallo(r.status);   // 409/422: alguien escribió a la vez → otra vuelta
      await dormir(1500);
    }
    if (!id) throw new Error('no se pudo anotar la búsqueda (GitHub ocupado); vuelve a pulsar');
    const t0 = Date.now();
    for (;;) {
      const s = Math.round((Date.now() - t0) / 1000);
      if (s > ESPERA_MAX) throw new Error('la computadora de la tienda no contestó en 7 minutos. ¿Está prendida y con internet? La búsqueda quedó anotada: vuelve a pulsar el botón más tarde y saldrá el resultado.');
      alAvanzar(`Buscando en internet… la computadora de la tienda suele contestar en menos de un minuto (van ${s < 60 ? s + ' s' : Math.floor(s / 60) + ' min ' + (s % 60) + ' s'}). Puedes seguir usando la página.`);
      await dormir(2000);   // 1-dic noche: antes 4000; la computadora ahora mira cada 3 s
      try {
        const { d } = await leer();
        const b = d.busquedas.find((x) => x.id === id);
        if (b && b.estado === 'lista') return b.resultado;
      } catch (_) { /* un fallo de red suelto no corta la espera */ }
    }
  }

  // Enlaces para abrir a mano en las tiendas que no se dejan leer solas.
  function enlaces(texto) {
    const t = encodeURIComponent(texto.trim()), g = (sitio) => `https://www.google.com/search?q=${encodeURIComponent(texto.trim() + ' site:' + sitio)}`;
    const ml = 'https://listado.mercadolibre.com.mx/' + encodeURIComponent(norm(texto).replace(/ /g, '-'));
    // 1-dic: Sephora ya se lee sola (sale en la lista de precios); se agregan las tiendas físicas que pidió el dueño
    // y que bloquean la lectura automática (Suburbia, Bodega Aurrera, Soriana, Sam's, Costco).
    return [['Mercado Libre', ml], ['Google Shopping', `https://www.google.com/search?tbm=shop&q=${t}`], ['Walmart', g('walmart.com.mx')],
      ['Palacio de Hierro', g('elpalaciodehierro.com')], ['Coppel', g('coppel.com')], ['Suburbia', g('suburbia.com.mx')],
      ['Bodega Aurrera', g('bodegaaurrera.com.mx')], ['Soriana', g('soriana.com')], ["Sam's", g('sams.com.mx')], ['Costco', g('costco.com.mx')]]
      .map(([n, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a>`).join(' · ');
  }

  const GEN = { hombre: 'hombre', mujer: 'mujer', unisex: 'unisex', h: 'hombre', m: 'mujer', u: 'unisex' };
  // Dibuja el resultado. botonesFicha(f) y botonSugerido(r) los pone cada página (agregar al pedido / a la tienda).
  function html(r, texto, { botonesFicha = () => '', botonSugerido = () => '' } = {}) {
    const fichas = (r.fichas || []).slice().sort((a, b) => (b.exacto ? 1 : 0) - (a.exacto ? 1 : 0));
    const of = (r.ofertas || []).slice();
    const mejor = Math.max(0, ...of.map((o) => o.coincide || 0));
    of.sort((a, b) => (b.coincide || 0) - (a.coincide || 0) || a.precio - b.precio);
    let h = '<div class="inet">';
    h += '<h3>Ficha del perfume <small>(Fragrantica, la enciclopedia de perfumes)</small></h3>';
    h += fichas.length ? fichas.map((f) => {
      // Notas en español como en el catálogo (notas_*, desde 1-dic); las búsquedas viejas solo traen la lista en inglés.
      const lista = (es, en) => es || (en && en.length ? en.slice(0, 5).join(', ') : '');
      const notas = [['Salida', lista(f.notas_salida, f.salida)], ['Corazón', lista(f.notas_corazon, f.corazon)], ['Fondo', lista(f.notas_fondo, f.fondo)]]
        .filter(([, v]) => v).map(([n, v]) => `<b>${n}:</b> ${esc(v)}`).join('<br>');
      const datos = [f.familia && 'Familia ' + f.familia.toLowerCase(), f.concentracion, (f.temporadas || []).length && f.temporadas.join(', ')]
        .filter(Boolean).join(' · ');
      const acordes = (f.acordes_es || []).slice(0, 5).join(', ');
      // De qué producto de tienda salió esta ficha (1-dic: el dueño veía los enlaces sin botón para agregarlos).
      const de = f.de_oferta ? `<small>🔎 Reconocida en el producto de ${esc(f.de_oferta.tienda)}: «${esc(f.de_oferta.titulo)}»</small>` : '';
      // Las fichas que salen de productos de tienda y no son lo que se escribió van cortas (foto, nombre, precio, botón)
      // y las notas se abren al tocar: hasta 8 por búsqueda (1-dic) harían la página muy larga en el celular.
      const corta = f.de_oferta && !f.exacto;
      const detalle = (x) => !x.trim() ? '' : corta ? `<details class="inet-mas"><summary>Ver notas y descripción</summary>${x}</details>` : x;
      // Su propio precio, si no es el del perfume principal (cada ficha con los productos que son ella).
      const sg = f.sugerido, sp = r.sugerido;
      const suyo = sg && !f.ya_en_base && !(sp && sp.con === sg.con && sp.sin === sg.sin && sp.de === sg.de)
        ? `<small><b>Precio sugerido para este:</b> con caja ${esc(pesos(sg.con))} · sin caja ${esc(pesos(sg.sin))} (${sg.referencia ? `sobre ${esc(pesos(sg.referencia))} de ` : ''}${esc(sg.de)})</small>` : '';
      return `<div class="inet-ficha" id="inet-f-${esc(f.fid)}"><img src="${esc(f.foto || '')}" alt="" loading="lazy" onerror="this.remove()">
        <div class="que"><b>${esc(f.nombre)}</b><small>${esc(f.marca)}${f.anio ? ' · ' + esc(f.anio) : ''}${GEN[f.genero] ? ' · ' + GEN[f.genero] : ''} · <a href="${esc(f.fuente)}" target="_blank" rel="noopener">ver ficha</a></small>
        <small>${f.ya_en_base ? '✓ Ya está en tu lista de perfumes (búscalo arriba por su nombre)' : '🆕 No está en tu lista: es nuevo o la lista no lo tenía'}${f.exacto === false ? ' · ⚠ el nombre no coincide del todo con lo que escribiste' : ''}</small>
        ${detalle(`${datos ? `<small>${esc(datos)}</small>` : ''}${notas ? `<small class="notas-inet">${notas}</small>` : ''}
        ${acordes ? `<small><b>Lo que más se siente:</b> ${esc(acordes)}</small>` : ''}
        ${f.descripcion ? `<small class="desc-inet">${esc(f.descripcion)}</small>` : ''}`)}${de}${suyo}${botonesFicha(f)}</div></div>`;
    }).join('') : '<p class="notas">No se encontró su ficha. Prueba escribiendo la marca y el nombre completo (por ejemplo «Lattafa Khamrah Dukhan»).</p>';
    h += '<h3>Precios en tiendas <small>(leídos ahora, en pesos)</small></h3>';
    // Si el producto se reconoció como una ficha de arriba, lleva el mismo botón para agregarlo (1-dic).
    const fichaDe = (o) => o.fid && fichas.find((f) => String(f.fid) === String(o.fid));
    h += of.length ? '<ul class="inet-precios">' + of.map((o) => { const fo = fichaDe(o); return `<li><span class="tienda">${esc(o.tienda)}</span>
        <a href="${esc(o.enlace)}" target="_blank" rel="noopener">${esc(o.titulo)}</a>
        <span class="cifra">${esc(pesos(o.precio))}${o.ml ? ' · ' + esc(o.ml) + ' ml' : ''}${(o.coincide || 0) < mejor && !fo ? ' · <i>parecido, no igual</i>' : ''}</span>
        ${fo ? `<span class="inet-es">Es <a href="#inet-f-${esc(fo.fid)}">${esc(fo.marca)} ${esc(fo.nombre)}</a> ${botonesFicha(fo)}</span>` : ''}</li>`; }).join('') + '</ul>'
      : '<p class="notas">Ninguna de las tiendas que se leen solas (Liverpool, Sephora y Amazon México) lo tiene con ese nombre.</p>';
    const s = r.sugerido;
    if (s) {
      // s.aviso lo escribe la computadora desde el 1-dic (tiendas físicas antes que Amazon); las búsquedas viejas no lo traen.
      const ojo = [s.kit && 'la referencia es un set o kit (Liverpool lo cobra casi igual que el frasco)', s.exacto === false && 'ninguna tienda lo tiene con todas las palabras que escribiste: revisa que sea el mismo perfume',
        s.aviso !== undefined ? s.aviso : (s.de !== 'Liverpool' && 'Liverpool no lo tiene: se usó el precio de Amazon, que suele ser más bajo')].filter(Boolean);
      const base = s.referencia ? `calculado sobre ${esc(pesos(s.referencia))} de ${esc(s.de)}${s.ml ? ' (' + esc(s.ml) + ' ml)' : ''}` : `es ${esc(s.de)}`;
      const m = s.mercado;
      const merc = m ? `<small>Con tu regla sobre el mercado de hoy saldría con caja ${esc(pesos(m.con))} · sin caja ${esc(pesos(m.sin))}${m.referencia ? ` (sobre ${esc(pesos(m.referencia))} de ${esc(m.de)})` : ''}</small>` : '';
      h += `<div class="inet-sug"><b>Precio sugerido:</b> con caja <b>${esc(pesos(s.con))}</b> · sin caja <b>${esc(pesos(s.sin))}</b>
        <small>${base}${ojo.length ? ' · ⚠ ' + esc(ojo.join('; ')) : ''}</small>${merc}${botonSugerido(r)}</div>`;
    }
    if ((r.avisos || []).length) h += `<p class="notas">Avisos: ${esc(r.avisos.join(' · '))}</p>`;
    h += `<p class="notas inet-mano">Otras tiendas (no se dejan leer solas; abren la búsqueda ya escrita): ${enlaces(texto)}</p></div>`;
    return h;
  }

  // Estilos propios (los mismos en las dos páginas).
  const css = document.createElement('style');
  css.textContent = `.inet{border-top:1px solid var(--niebla,#ddd);margin-top:10px;padding-top:6px}
.inet h3{font-size:15px;margin:12px 0 6px}.inet h3 small{font-weight:400;color:var(--suave,#777);font-size:12px}
.inet-ficha{display:flex;gap:10px;align-items:flex-start;padding:8px 0;border-top:1px solid var(--niebla,#ddd)}
.inet-ficha img{width:64px;height:auto;flex:none;border-radius:6px;background:#fff}
.inet-ficha .que{flex:1 1 auto;min-width:0;font-size:14px}.inet-ficha small{display:block;color:var(--suave,#777);font-size:12px;margin-top:2px}
.inet-ficha .notas-inet,.inet-ficha .desc-inet{line-height:1.35}.inet-ficha .btn{min-height:36px;padding:0 10px;font-size:13px;margin:6px 6px 0 0}
.inet-precios{list-style:none;margin:0;padding:0}.inet-precios li{padding:6px 0;border-top:1px solid var(--niebla,#ddd);font-size:13px;overflow-wrap:anywhere}
.inet-precios .tienda{display:inline-block;font-weight:600;margin-right:6px}.inet-precios .cifra{display:block;color:var(--suave,#777)}
.inet-mas summary{cursor:pointer;font-size:12px;color:var(--suave,#777);margin-top:4px}.inet-mas small{display:block}
.inet-precios .inet-es{display:block;margin-top:4px}.inet-precios .inet-es .btn{min-height:34px;padding:0 10px;font-size:13px;margin:4px 6px 0 0}.inet-precios .inet-es .ya{display:inline-block;margin-left:6px;color:var(--suave,#777)}
.inet-sug{margin:10px 0;padding:10px;border-radius:8px;background:rgba(0,0,0,.04);font-size:14px}.inet-sug small{display:block;color:var(--suave,#777);font-size:12px;margin-top:4px}
.inet-sug .btn{min-height:36px;padding:0 10px;font-size:13px;margin:8px 6px 0 0}.inet-mano a{white-space:nowrap}
.inet-boton{margin-top:8px;width:100%}`;
  document.head.appendChild(css);

  window.BuscarInternet = { pedir, html, enlaces, norm };
})();
