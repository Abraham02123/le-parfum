// Pantalla de la tienda: portada por familias, catálogo con filtros, ficha, carrito y pedido.
(function () {
  const C = window.TIENDA_CONFIG, L = window.Logica, D = window.Datos;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const dinero = (n) => L.dinero(n, C);
  const WA = String(C.whatsapp || '').replace(/\D/g, '');
  const POR_PAGINA = 48;
  // Color de cada familia de aroma: tiñe la punta de las tiras de la portada y el frasco dibujado cuando falta foto.
  const TONOS = { Floral: '#C9879A', Dulce: '#C08A4E', Amaderada: '#7A5B3E', Oriental: '#9A4433', Fresca: '#6E9DA6',
    'Cítrica': '#D2AE3C', Frutal: '#C9625A', 'Aromática': '#6F8A5C', 'Cuero y oud': '#4A2340',
    Especiada: '#A8553C', 'Ámbar': '#B97A2B', 'Acuática': '#6AA3C4', Oud: '#5A3A2E' };
  const PARA = { mujer: 'Para ella', hombre: 'Para él', unisex: 'Para todos' };
  const CATEGORIAS = [['todos', 'Todos'], ['mujer', 'Mujer'], ['hombre', 'Hombre'], ['unisex', 'Unisex'],
    ['arabe', 'Árabes'], ['disenador', 'Diseñador'], ['nicho', 'Nicho'], ['ofertas', 'Ofertas'], ['favoritos', '♥ Guardados']];

  let catalogo = [], visibles = POR_PAGINA;
  const f = { q: '', categoria: 'todos', marcas: [], familias: [], temporadas: [], concentraciones: [], tamanos: [], min: '', max: '', soloDisponibles: false, orden: 'destacados' };
  let carrito = [];
  try { carrito = JSON.parse(localStorage.getItem('tienda_carrito') || '[]'); } catch { carrito = []; }
  // Favoritos: el visitante marca con ♥ los que le gustan y los vuelve a encontrar en la pestaña «Guardados»,
  // aunque cierre la página (se guardan en su propio navegador, no en ningún servidor).
  let favs;
  try { favs = new Set(JSON.parse(localStorage.getItem('tienda_favoritos') || '[]').map(String)); } catch { favs = new Set(); }

  const nombreCompleto = (p) => `${p.marca} ${p.nombre}`;
  const corazon = (p) => `<button class="fav" data-fav="${p.id}" aria-pressed="${favs.has(String(p.id))}" aria-label="Guardar ${esc(nombreCompleto(p))} en favoritos">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg></button>`;
  const waLink = (texto) => `https://wa.me/${WA}?text=${encodeURIComponent(texto)}`;

  // ── Imagen o frasco dibujado si todavía no hay foto ─────────────────────
  const imagen = (p, grande) => p.imagen_url
    ? `<img src="${esc(p.imagen_url)}" alt="Frasco de ${esc(nombreCompleto(p))}" ${grande ? '' : 'loading="lazy"'} decoding="async" width="375" height="500">`
    : `<div class="frasco" style="--tono:${TONOS[p.familia] || '#B97A2B'}"><span>${esc(p.marca)}</span></div>`;

  function aviso(t) { const el = $('#toast'); el.textContent = t; el.hidden = false; clearTimeout(aviso.t); aviso.t = setTimeout(() => (el.hidden = true), 2400); }

  // ── Portada: una tira de papel secante por familia de aroma ─────────────
  function armarTiras() {
    const cuenta = {};
    catalogo.forEach((p) => { if (p.familia) cuenta[p.familia] = (cuenta[p.familia] || 0) + 1; });
    const familias = Object.keys(cuenta).sort((a, b) => cuenta[b] - cuenta[a]).slice(0, 9);
    $('#tiras').innerHTML = familias.map((fa, i) => `<button class="tira${f.familias.includes(fa) ? ' activa' : ''}" data-familia="${esc(fa)}"
      style="--tono:${TONOS[fa] || '#B97A2B'}" aria-pressed="${f.familias.includes(fa)}">
      <span class="tira-nombre">${esc(fa)}</span><span class="tira-cuenta">${cuenta[fa]}</span></button>`).join('');
  }

  // ── Filtros ─────────────────────────────────────────────────────────────
  function casillas(id, campo, clave, valores, etiqueta = (v) => v) {
    // Un perfume puede ir con varias épocas (p.temporadas es una lista): cuenta si la lista la incluye.
    const cuenta = (v) => catalogo.filter((p) => (Array.isArray(p[clave]) ? p[clave].includes(v) : String(p[clave]) === String(v))).length;
    $(id).innerHTML = valores.map((v) => `<label class="casilla" data-texto="${esc(L.norm(etiqueta(v)))}"><input type="checkbox" value="${esc(v)}" data-campo="${campo}"
      ${f[campo].includes(String(v)) ? 'checked' : ''}><span>${esc(etiqueta(v))}</span><em>${cuenta(v)}</em></label>`).join('');
    $(id).closest('.grupo').hidden = valores.length < 2;
  }
  function armarFiltros() {
    const unicos = (k) => [...new Set(catalogo.map((p) => p[k]).filter((v) => v != null && v !== ''))];
    casillas('#f-marcas', 'marcas', 'marca', unicos('marca').sort((a, b) => a.localeCompare(b)));
    casillas('#f-familias', 'familias', 'familia', unicos('familia').sort());
    casillas('#f-temporadas', 'temporadas', 'temporadas', L.TEMPORADAS.filter((t) => catalogo.some((p) => (p.temporadas || []).includes(t))),
      (v) => `${L.EMOJI_TEMPORADA[v]} ${v}`);
    casillas('#f-concentraciones', 'concentraciones', 'concentracion', unicos('concentracion').sort());
    casillas('#f-tamanos', 'tamanos', 'ml', unicos('ml').sort((a, b) => a - b), (v) => v + ' ml');
    armarPestanas();
  }
  function armarPestanas() {
    const hay = (c) => c === 'todos' || c === f.categoria || (c === 'favoritos' ? favs.size > 0
      : catalogo.some((p) => p.genero === c || p.tipo === c || (c === 'ofertas' && p.precio_antes > p.precio)));
    $('#categorias').innerHTML = CATEGORIAS.filter(([v]) => hay(v)).map(([v, t]) =>
      `<button class="pestana${v === f.categoria ? ' activa' : ''}" data-cat="${v}" aria-pressed="${v === f.categoria}">${t}${v === 'favoritos' ? ` (${favs.size})` : ''}</button>`).join('');
  }
  function alternarFav(id) {
    id = String(id);
    if (window.Contar) { const p = catalogo.find((x) => String(x.id) === id); Contar('favorito', p ? nombreCompleto(p) : id, favs.has(id) ? 'quitado' : 'guardado'); }
    if (favs.has(id)) { favs.delete(id); aviso('Quitado de tus guardados'); } else { favs.add(id); aviso('Guardado: lo encuentras en la pestaña ♥ Guardados'); }
    try { localStorage.setItem('tienda_favoritos', JSON.stringify([...favs])); } catch { /* sin espacio: siguen en memoria */ }
    $$(`[data-fav="${id}"]`).forEach((b) => b.setAttribute('aria-pressed', favs.has(id)));
    if (f.categoria === 'favoritos' && !favs.size) f.categoria = 'todos';
    armarPestanas();
    if (f.categoria === 'favoritos' || f.categoria === 'todos') pintar();
  }

  function activos() {
    const chips = [];
    if (f.q) chips.push(['q', '', `«${f.q}»`]);
    for (const c of ['familias', 'temporadas', 'marcas', 'concentraciones', 'tamanos']) f[c].forEach((v) => chips.push([c, v, c === 'tamanos' ? v + ' ml' : c === 'temporadas' ? `${L.EMOJI_TEMPORADA[v]} ${v}` : v]));
    if (f.min !== '' || f.max !== '') chips.push(['precio', '', `${f.min !== '' ? dinero(+f.min) : '0'} a ${f.max !== '' ? dinero(+f.max) : 'más'}`]);
    if (f.soloDisponibles) chips.push(['disp', '', 'Solo disponibles ahora']);
    $('#activos').innerHTML = chips.map(([c, v, t]) => `<button class="quitar" data-quitar="${c}" data-valor="${esc(v)}" aria-label="Quitar filtro ${esc(t)}">${esc(t)}<span aria-hidden="true">×</span></button>`).join('');
    const n = chips.length;
    $('#abrir-filtros').textContent = n ? `Filtros (${n})` : 'Filtros';
  }

  // ── Catálogo ────────────────────────────────────────────────────────────
  // Cada perfume tiene dos versiones con su precio (27-nov): con caja y sin caja. Cada botón agrega esa versión.
  // La versión que hay ahora se marca con un punto verde. 5-dic (orden del dueño): la que no hay va en gris y no se
  // puede elegir; antes se podía pedir igual («te lo conseguimos»). Volver: L.SE_PUEDE_ENCARGAR = true en logica.js.
  const CAJAS = [['con', 'Con caja'], ['sin', 'Sin caja']];
  const opciones = (p, clase, etiqueta, sub) => CAJAS.map(([caja, t]) => {
    const h = L.hay(p, caja), se = L.elegible(p, caja);
    // 5-dic: la versión que no hay va en gris y no se puede elegir (L.SE_PUEDE_ENCARGAR = false).
    return `<button class="${clase}${h ? ' hay' : ''}${se ? '' : ' agotado'}" data-agregar="${p.id}" data-caja="${caja}"${se ? '' : ' disabled aria-disabled="true"'} aria-label="${se ? etiqueta(caja) : t + ': no disponible'}">
      <span class="op-caja">${t}</span><b class="op-precio">${dinero(L.precioDe(p, caja))}</b>${sub ? `<small>${se ? sub(h) : L.TEXTO_NO_HAY}</small>` : ''}</button>`;
  }).join('');
  // Épocas del año en la tarjeta: solo los dibujitos (🌸 ☀️ 🍂 ❄️), con el texto para quien pasa el dedo o usa lector.
  const epocas = (p) => (p.temporadas || []).length
    ? `<span class="t-temporadas" title="${esc(L.textoTemporadas(p))}" aria-label="${esc(L.textoTemporadas(p))}">${p.temporadas.map((t) => L.EMOJI_TEMPORADA[t]).join(' ')}</span>` : '';
  function tarjeta(p) {
    const d = L.disponibilidad(p);
    const oferta = p.precio_antes > p.precio;
    return `<article class="tarjeta" data-id="${p.id}">${corazon(p)}
      <button class="foto" data-ver="${p.id}" aria-label="Ver ${esc(nombreCompleto(p))}">${imagen(p)}
        ${oferta ? `<span class="sello">Oferta</span>` : ''}</button>
      <div class="datos-tarjeta">
        <p class="t-marca">${esc(p.marca)}</p>
        <h3><a class="enlace-ficha" href="p/${p.id}.html" data-ver="${p.id}">${esc(p.nombre)}</a></h3>
        <p class="t-familia">${p.familia ? `<i style="--tono:${TONOS[p.familia] || '#B97A2B'}"></i>${esc(p.familia)}` : ''}${epocas(p)}</p>
        <div class="t-precios">${opciones(p, 'opcion-precio', (caja) => `Agregar ${esc(nombreCompleto(p))} ${caja} caja al carrito`)}</div>
        <p class="disp ${d.clase}">${esc(d.texto)}</p>
      </div></article>`;
  }

  // Para el contador (contar.js): los filtros elegidos, en palabras; vacío si no hay ninguno.
  const describirFiltros = () => [
    f.categoria !== 'todos' && `categoría: ${f.categoria}`,
    f.marcas.length && `marca: ${f.marcas.join(', ')}`,
    f.familias.length && `olor: ${f.familias.join(', ')}`,
    f.temporadas.length && `temporada: ${f.temporadas.join(', ')}`,
    f.concentraciones.length && `concentración: ${f.concentraciones.join(', ')}`,
    f.tamanos.length && `tamaño: ${f.tamanos.join(', ')}`,
    (f.min || f.max) && `precio: ${f.min || 0} a ${f.max || 'más'}`,
    f.soloDisponibles && 'solo disponibles',
    f.orden !== 'destacados' && `orden: ${f.orden}`,
  ].filter(Boolean).join(' · ');
  function pintar() {
    const lista = f.categoria === 'favoritos'
      ? L.filtrar(catalogo, { ...f, categoria: 'todos' }).filter((p) => favs.has(String(p.id)))
      : L.filtrar(catalogo, f);
    $('#conteo').textContent = `${lista.length} ${lista.length === 1 ? 'perfume' : 'perfumes'}`;
    $('#ver-resultados').textContent = `Ver ${lista.length} ${lista.length === 1 ? 'perfume' : 'perfumes'}`;
    if (window.Contar) { Contar.buscar(f.q, lista.length); Contar.filtros(describirFiltros(), lista.length); }
    $('#rejilla').innerHTML = lista.slice(0, visibles).map(tarjeta).join('');
    const quedan = lista.length - visibles;
    $('#mas').hidden = quedan <= 0;
    $('#mas').textContent = `Mostrar más (${quedan > 0 ? quedan : 0} restantes)`;
    $('#vacio').hidden = lista.length > 0;
    $('#vacio-texto').textContent = f.categoria === 'favoritos'
      ? 'Ninguno de tus guardados coincide con estos filtros.'
      : 'Prueba con otra palabra o quita algún filtro. Si buscas uno que no está, escríbenos y lo conseguimos.';
    $$('.pestana').forEach((b) => { const a = b.dataset.cat === f.categoria; b.classList.toggle('activa', a); b.setAttribute('aria-pressed', a); });
    $$('.tira').forEach((b) => { const a = f.familias.includes(b.dataset.familia); b.classList.toggle('activa', a); b.setAttribute('aria-pressed', a); });
    activos();
  }
  const repintar = () => { visibles = POR_PAGINA; pintar(); };

  // ── Ficha de un perfume ─────────────────────────────────────────────────
  const piramide = (t, notas) => notas ? `<div class="capa-nota"><h4>${t}</h4><p>${notas.split(',').map((n) => `<span>${esc(n.trim())}</span>`).join('')}</p></div>` : '';
  function abrirFicha(id) {
    const p = catalogo.find((x) => String(x.id) === String(id)); if (!p) return;
    window.Contar && Contar('ficha', nombreCompleto(p), p.id);
    const d = L.disponibilidad(p);
    const acordes = (p.acordes || []).slice(0, 5);
    const parecidos = catalogo.filter((x) => x.id !== p.id && x.familia === p.familia && x.genero === p.genero)
      .sort(L.ORDENES.destacados).slice(0, 4);
    const detalles = [p.concentracion, p.ml && p.ml + ' ml', PARA[p.genero], L.textoTemporadas(p), p.anio && `Lanzado en ${p.anio}`].filter(Boolean);
    $('#ficha-contenido').innerHTML = `
      <div class="ficha-foto">${imagen(p, true)}${corazon(p)}</div>
      <div class="ficha-texto">
        <p class="f-marca">${esc(p.marca)}</p>
        <h2 id="ficha-titulo">${esc(p.nombre)}</h2>
        <ul class="f-detalles">${detalles.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
        <p class="f-elige">Elige cómo lo quieres y se agrega a tu carrito:</p>
        <div class="f-opciones">${opciones(p, 'opcion-ficha', (caja) => `Agregar ${esc(nombreCompleto(p))} ${caja} caja al carrito`,
          (h) => h ? 'Disponible ahora' : 'Te lo conseguimos en 2 días a 1 semana')}</div>
        ${C.preciosReferencia ? `<p class="f-nota-precio">Precio de referencia. Te confirmamos el precio final y la presentación por WhatsApp antes de enviar.</p>` : ''}
        <p class="disp ${d.clase}">${esc(d.texto)}</p>
        <div class="f-comprar">
          ${WA ? `<a class="btn btn-borde" target="_blank" rel="noopener" href="${waLink(`Hola, me interesa ${nombreCompleto(p)}. ¿Lo tienen con caja o sin caja?`)}">Preguntar por WhatsApp</a>` : ''}
        </div>
        ${acordes.length ? `<section class="f-acordes"><h3>Cómo huele</h3>${acordes.map((a, i) => `<div class="acorde"><span>${esc(a)}</span><b style="--ancho:${100 - i * 16}%"></b></div>`).join('')}</section>` : ''}
        ${(p.notas_salida || p.notas_corazon || p.notas_fondo) ? `<section class="f-piramide"><h3>Sus notas</h3>
          ${piramide('Salida', p.notas_salida)}${piramide('Corazón', p.notas_corazon)}${piramide('Fondo', p.notas_fondo)}</section>` : ''}
        ${p.descripcion ? `<p class="f-desc">${esc(p.descripcion)}</p>` : ''}
        <button class="enlace" data-compartir="${p.id}">Copiar enlace de este perfume</button>
      </div>
      ${parecidos.length ? `<section class="parecidos"><h3>Si te gusta, prueba también</h3><div class="mini-rejilla">${parecidos.map((x) =>
        `<button class="mini" data-ver="${x.id}">${imagen(x)}<span class="mini-marca">${esc(x.marca)}</span><span class="mini-nombre">${esc(x.nombre)}</span></button>`).join('')}</div></section>` : ''}`;
    abrir('#capa-ficha');
    $('#capa-ficha .panel').scrollTop = 0;
    history.replaceState(null, '', '#p=' + p.id);
    recordarVisto(p.id);
    document.title = `${nombreCompleto(p)} | ${C.nombre}`;
  }

  // ── Vistos hace poco: los últimos 8 perfumes abiertos, guardados en este navegador ─────
  let vistos; try { vistos = JSON.parse(localStorage.getItem('tienda_vistos') || '[]').map(String); } catch { vistos = []; }
  function recordarVisto(id) {
    vistos = [String(id), ...vistos.filter((x) => x !== String(id))].slice(0, 8);
    try { localStorage.setItem('tienda_vistos', JSON.stringify(vistos)); } catch { /* sin espacio: se pierde solo esta lista */ }
    pintarVistos();
  }
  function pintarVistos() {
    const lista = vistos.map((id) => catalogo.find((x) => String(x.id) === id)).filter(Boolean);
    $('#vistos').hidden = lista.length === 0;
    $('#fila-vistos').innerHTML = lista.map((x) =>
      `<button class="mini" data-ver="${x.id}">${imagen(x)}<span class="mini-marca">${esc(x.marca)}</span><span class="mini-nombre">${esc(x.nombre)}</span></button>`).join('');
  }

  // ── Carrito ─────────────────────────────────────────────────────────────
  const guardarCarrito = () => { try { localStorage.setItem('tienda_carrito', JSON.stringify(carrito)); } catch { /* navegador sin espacio: el carrito sigue en memoria */ } };
  // Carritos guardados antes del 27-nov no tienen «caja»: cuentan como «sin caja» (el precio que se mostraba entonces).
  const cajaDe = (l) => (l.caja === 'con' ? 'con' : 'sin');
  const mismaLinea = (l, id, caja) => String(l.perfume_id) === String(id) && cajaDe(l) === caja;
  function agregar(id, caja) {
    caja = caja === 'con' ? 'con' : 'sin';
    const p = catalogo.find((x) => String(x.id) === String(id)); if (!p) return;
    if (!L.elegible(p, caja)) return; // 5-dic: la versión que no hay no entra al carrito
    window.Contar && Contar('carrito', nombreCompleto(p), caja + ' caja', L.precioDe(p, caja));
    const l = carrito.find((x) => mismaLinea(x, id, caja));
    if (l) l.cantidad = Math.min(50, l.cantidad + 1); else carrito.push({ perfume_id: p.id, caja, cantidad: 1 });
    guardarCarrito(); pintarCarrito();
    aviso(`${p.nombre}, ${caja} caja, está en tu carrito`);
    const c = $('#abrir-carrito'); c.classList.remove('late'); void c.offsetWidth; c.classList.add('late');
  }
  const lineasValidas = () => carrito.map((l) => ({ ...l, caja: cajaDe(l), p: catalogo.find((x) => x.id === l.perfume_id) })).filter((l) => l.p);
  function pintarCarrito() {
    const ls = lineasValidas();
    const n = ls.reduce((s, l) => s + l.cantidad, 0);
    $('#cuenta-carrito').textContent = n; $('#cuenta-carrito').hidden = !n;
    const subtotal = ls.reduce((s, l) => s + l.cantidad * L.precioDe(l.p, l.caja), 0);
    const promo = L.promoVigente(C), d = L.descuentoPromo(n, subtotal, promo), total = d.total;
    pintarPromoCarrito(n, subtotal, d);
    // 30-nov 18:00 (dueño: «enseñándole al cliente el precio que pagará… y agregando lo que se ahorra y el porcentaje»):
    // también junto al total del paso de pedido.
    const ah = $('#ahorro-pedido');
    if (ah) { ah.hidden = !d.pct; ah.textContent = d.pct ? `Te ahorras ${dinero(d.monto)} (${d.pct} % de descuento por llevar ${n} perfumes)` : ''; }
    $('#lineas-carrito').innerHTML = ls.length ? ls.map((l) => {
      const ya = L.hay(l.p, l.caja);
      return `<li class="linea"><div class="linea-foto">${imagen(l.p)}</div><div class="linea-texto"><b>${esc(l.p.nombre)}</b><small>${esc(l.p.marca)} · <span class="linea-caja">${l.caja === 'con' ? 'Con caja' : 'Sin caja'}</span></small>
        <small class="${ya ? 'ya-txt' : 'encargo-txt'}">${ya ? 'Disponible ahora' : 'Te lo conseguimos en 2 días a 1 semana'}</small></div>
        <div class="cant"><button data-c="-1" data-id="${l.p.id}" data-caja="${l.caja}" aria-label="Quitar uno">−</button><span>${l.cantidad}</span><button data-c="1" data-id="${l.p.id}" data-caja="${l.caja}" aria-label="Agregar uno">+</button></div>
        <b class="linea-precio">${dinero(l.cantidad * L.precioDe(l.p, l.caja))}</b></li>`;
    }).join('') : '<li class="vacio-carrito">Tu carrito está vacío. Elige un perfume y pulsa «Con caja» o «Sin caja».</li>';
    $('#total-carrito').textContent = dinero(total);
    $('#total-pedido').textContent = dinero(total);
    $('#vaciar-carrito').hidden = !ls.length;
    const hayEncargo = ls.some((l) => !L.hay(l.p, l.caja));
    $('#nota-encargo').hidden = !hayEncargo;
    $('#nota-precios').hidden = !(C.preciosReferencia && ls.length);
    $('#ir-pagar').disabled = !ls.length;
  }

  // Promoción por cantidad (30-nov): en el carrito, el subtotal y lo descontado; con menos perfumes de los que hacen
  // falta, cuántos más faltan para el siguiente escalón. Antes de que empiece, solo se anuncia.
  function pintarPromoCarrito(n, subtotal, d) {
    const P = C.promo, est = L.estadoPromo(P), caja = $('#promo-carrito');
    if (est === 'no' || !n) { caja.hidden = true; return; }
    const sig = P.escalones.filter(([m, p]) => m > n && p > d.pct).sort((a, b) => a[0] - b[0])[0];
    const falta = sig && `Agrega ${sig[0] - n} perfume${sig[0] - n === 1 ? '' : 's'} más y tu descuento sube al ${sig[1]} %.`;
    // Antes del 1-dic (anunciada) no se descuenta, pero se le enseña al cliente cuánto pagaría y cuánto se ahorraría
    // con lo que ya lleva (30-nov 18:00). Desde el 1-dic (vigente): subtotal, descuento, «te ahorras» y el total abajo.
    const prev = est === 'anunciada' ? L.descuentoPromo(n, subtotal, P) : null;
    const falta2 = prev && P.escalones.filter(([m, p]) => m > n && p > prev.pct).sort((a, b) => a[0] - b[0])[0];
    caja.innerHTML = est === 'anunciada'
      ? (prev.pct
        ? `<span class="promo-nota">${esc(P.nombre)}, del 1 al 31 de diciembre: con estos ${n} perfumes pagarás <b>${dinero(prev.total)}</b> en vez de ${dinero(subtotal)}. Te ahorras <b>${dinero(prev.monto)}</b> (${prev.pct} % de descuento).</span>`
        : `<span class="promo-nota">${esc(P.nombre)}: del 1 al 31 de diciembre, ${P.escalones.map(([m, p]) => `${m} perfumes ${p} %`).join(' · ')}.</span>`)
        + (falta2 ? `<span class="promo-nota">Agrega ${falta2[0] - n} perfume${falta2[0] - n === 1 ? '' : 's'} más y tu descuento sube al ${falta2[1]} %.</span>` : '')
      : (d.pct ? `<span class="promo-fila"><span>Subtotal</span><span>${dinero(subtotal)}</span></span>
          <span class="promo-fila promo-ahorro"><span>${esc(P.nombre)} · ${d.pct} % de descuento</span><span>−${dinero(d.monto)}</span></span>
          <span class="promo-fila promo-ahorro promo-te-ahorras"><span>Te ahorras</span><span>${dinero(d.monto)} (${d.pct} %)</span></span>` : '')
        + (falta ? `<span class="promo-nota">${falta}</span>` : '');
    caja.hidden = !caja.innerHTML.trim();
  }

  // Aviso de la promoción arriba de la tienda (30-nov). Se arma con los escalones de config.js: cambiar ahí los
  // porcentajes cambia también el aviso, el carrito y el mensaje.
  function pintarAvisoPromo() {
    const P = C.promo, est = L.estadoPromo(P), a = $('#aviso-promo');
    if (!a || est === 'no') return;
    const ult = P.escalones.length - 1;
    $('#promo-escalones').innerHTML = P.escalones.map(([m, p], i) =>
      `<li><b>${p} %</b><span>al llevar ${m} perfumes${i === ult ? ' o más' : ''}</span></li>`).join('');
    a.hidden = false;
  }

  // ── Pedido ──────────────────────────────────────────────────────────────
  function textoWhatsApp(r, datos) {
    const lin = r.items.map((l) => `- ${l.cantidad} × ${l.nombre}: ${dinero(l.precio * l.cantidad)}${l.por_encargo ? ` (no disponible ahora: ${L.PLAZO})` : ''}`);
    // Solo lo que el cliente quiso poner: todo es opcional (26-nov); la dirección se pide por WhatsApp.
    const pago = { contra_entrega: 'efectivo al recibir', transferencia: 'transferencia', en_linea: 'tarjeta en línea' }[datos.metodo_pago];
    const extra = [datos.nombre && `Nombre: ${datos.nombre}`, pago && `Prefiero pagar con: ${pago}`, datos.notas && `Comentarios: ${datos.notas}`].filter(Boolean);
    // Sin el código del pedido (27-nov: «quita el código como este: (W2OK0O) en el mensaje»).
    // Con la promoción (30-nov) el mensaje dice el subtotal, cuánto se descontó y el total ya rebajado.
    const promo = r.descuento > 0 ? [`Subtotal: ${dinero(r.subtotal)}`, `${(C.promo && C.promo.nombre) || 'Descuento'} (${r.pct} %): −${dinero(r.descuento)}`] : [];
    const ahorro = r.descuento > 0 ? [`Me ahorro: ${dinero(r.descuento)} (${r.pct} % de descuento)`] : [];
    return ['Hola, quiero hacer este pedido:', ...lin, ...promo, `Total: ${dinero(r.total)}`, ...ahorro, ...(extra.length ? ['', ...extra] : [])].join('\n').trim();
  }
  let ultimoPedido = null;   // para contar «pedido_enviado» al pulsar el botón de WhatsApp
  async function confirmar(e) {
    e.preventDefault();
    // «Omitir esto y hacer mi pedido»: se manda solo el pedido, sin nada de lo escrito en el formulario.
    const omitir = e.submitter && e.submitter.id === 'omitir';
    const datos = omitir ? {} : Object.fromEntries([...new FormData(e.target).entries()].map(([k, v]) => [k, String(v).trim()]));
    const btn = $('#confirmar'); btn.disabled = true; $('#error-pedido').hidden = true;
    try {
      const lineasContador = lineasValidas();
      const r = await D.crearPedido({ ...datos, items: lineasValidas().map((l) => ({ perfume_id: l.perfume_id, caja: l.caja, cantidad: l.cantidad })) });
      const enc = r.items.reduce((s, l) => s + (l.por_encargo || 0), 0);
      ultimoPedido = { resumen: lineasContador.map((l) => `${l.cantidad} × ${nombreCompleto(l.p)} (${l.caja} caja)`).join(' · '), total: r.total };
      window.Contar && Contar('pedido', ultimoPedido.resumen, D.modo, r.total);
      cerrar('#capa-pedido');
      if (D.modo === 'whatsapp') {
        $('#titulo-listo').textContent = 'Falta un paso: envíalo';
        $('#texto-listo').textContent = `Pulsa el botón y se abrirá WhatsApp con tu pedido ya escrito. Solo tienes que enviarlo; ahí te pedimos la dirección y acordamos la entrega y el pago. Total ${dinero(r.total)}${r.descuento > 0 ? `, ya con el ${r.pct} % de descuento de la ${(C.promo && C.promo.nombre || 'promoción').toLowerCase()} (te ahorras ${dinero(r.descuento)})` : ''}.${enc ? ` Lo que no está disponible ahora te lo conseguimos en 2 días a 1 semana.` : ''} Tu carrito se queda guardado por si quieres cambiar algo o volver a enviarlo.`;
      } else {
        $('#titulo-listo').textContent = '¡Pedido recibido!';
        $('#texto-listo').textContent = `Tu pedido #${r.id} por ${dinero(r.total)} quedó registrado. Te contactaremos para coordinar la entrega y el pago.${enc ? ` ${enc} ${enc === 1 ? 'unidad va' : 'unidades van'} por encargo: te avisamos el plazo.` : ''}`;
        carrito = []; guardarCarrito(); pintarCarrito();
        catalogo = await D.perfumes(); pintar();
      }
      const w = $('#whatsapp-listo');
      w.hidden = !WA;
      if (WA) w.href = waLink(textoWhatsApp(r, datos));
      w.textContent = D.modo === 'whatsapp' ? 'Enviar mi pedido por WhatsApp' : 'Avisar por WhatsApp (opcional)';
      abrir('#capa-listo');
    } catch (err) {
      $('#error-pedido').textContent = err.message.startsWith('Falta') ? 'Completa nombre, teléfono y dirección.' : 'No se pudo registrar: ' + err.message;
      $('#error-pedido').hidden = false;
    } finally { btn.disabled = false; }
  }

  // ── «¿Qué perfume me va?»: cuatro preguntas que se traducen a los mismos filtros del catálogo ─────
  // No inventa nada: cada respuesta pone un filtro que el visitante después ve (y puede quitar) en el catálogo.
  const OLORES = [
    ['Flores', 'Rosa, jazmín, flor de azahar', ['Floral']],
    ['Dulce', 'Vainilla, caramelo, chocolate', ['Dulce']],
    ['Fresco y limpio', 'Como recién bañado: limón, lavanda, menta', ['Cítrica', 'Aromática', 'Fresca']],
    ['Cálido, para la noche', 'Ámbar, especias, incienso', ['Oriental']],
    ['Madera y cuero', 'Sándalo, cedro, cuero, oud', ['Amaderada', 'Cuero y oud']],
    ['Frutal', 'Durazno, frutos rojos, piña', ['Frutal']],
  ];
  // Se filtra por el precio sin caja (el más bajo de cada perfume): 750 / 850 / 950 desde el 27-nov.
  const PRESUPUESTOS = [['Los más económicos', '', 799], ['Intermedios', 800, 899], ['Los más finos', 900, ''], ['Me da igual', '', '']];
  function rangoPresupuesto([, min, max]) {
    const en = catalogo.filter((p) => (min === '' || p.precio >= min) && (max === '' || p.precio <= max));
    if (!en.length) return '';
    const r = (k) => { const v = en.map((p) => L.precioDe(p, k)); const a = Math.min(...v), b = Math.max(...v); return a === b ? dinero(a) : `${dinero(a)} a ${dinero(b)}`; };
    return `Sin caja ${r('sin')} · con caja ${r('con')}`;
  }
  const quiz = { paso: 0, categoria: 'todos', familias: [], temporadas: [], min: '', max: '' };
  function pintarQuiz() {
    const familiasHay = new Set(catalogo.map((p) => p.familia));
    const pasos = [
      ['¿Para quién es?', [['Para ella', 'mujer'], ['Para él', 'hombre'], ['Me da igual', 'todos']].map(([t, v]) =>
        `<button class="opcion-quiz" data-q="categoria" data-v="${v}">${t}</button>`)],
      ['¿Qué olor te gusta más?', OLORES.map(([t, d, fs], i) => fs.some((x) => familiasHay.has(x))
        ? `<button class="opcion-quiz" data-q="olor" data-v="${i}"><b>${t}</b><small>${d}</small></button>` : '')],
      ['¿Para qué época del año?', [...L.TEMPORADAS.map((t) => [`${L.EMOJI_TEMPORADA[t]} ${t}`, t]), ['Todo el año / me da igual', '']].map(([t, v]) =>
        `<button class="opcion-quiz" data-q="temporada" data-v="${v}">${t}</button>`)],
      ['¿Cuánto quieres gastar?', PRESUPUESTOS.map((b, i) => { const r = b[1] === '' && b[2] === '' ? '' : rangoPresupuesto(b);
        return `<button class="opcion-quiz" data-q="precio" data-v="${i}"><b>${b[0]}</b>${r ? `<small>${r}</small>` : ''}</button>`; })],
    ];
    const [titulo, opciones] = pasos[quiz.paso];
    $('#quiz-paso').textContent = `Pregunta ${quiz.paso + 1} de ${pasos.length}`;
    $('#titulo-quiz').textContent = titulo;
    $('#quiz-opciones').innerHTML = opciones.join('');
    $('#quiz-atras').hidden = quiz.paso === 0;
  }
  function responderQuiz(q, v) {
    window.Contar && Contar('quiz', q, q === 'olor' ? (OLORES[+v] || [])[0] : q === 'precio' ? (PRESUPUESTOS[+v] || [])[0] : String(v || 'me da igual'));
    if (q === 'categoria') quiz.categoria = v;
    if (q === 'olor') quiz.familias = OLORES[+v][2];
    if (q === 'temporada') quiz.temporadas = v ? [v] : [];
    if (q === 'precio') [, quiz.min, quiz.max] = PRESUPUESTOS[+v];
    if (quiz.paso < 3) { quiz.paso += 1; pintarQuiz(); return; }
    // Se aplica como filtros normales, para que el visitante vea por qué salen esos y pueda cambiarlos.
    const familias = quiz.familias.filter((x) => catalogo.some((p) => p.familia === x));
    Object.assign(f, { q: '', categoria: quiz.categoria, marcas: [], familias, temporadas: quiz.temporadas.slice(), concentraciones: [], tamanos: [],
      min: String(quiz.min), max: String(quiz.max), soloDisponibles: false, orden: 'destacados' });
    // Si la combinación no da ninguno, se suelta primero el precio y después la época (el olor es lo que más pesa).
    let n = L.filtrar(catalogo, f).length, relajado = '';
    if (!n && (f.min || f.max)) { f.min = f.max = ''; n = L.filtrar(catalogo, f).length; relajado = 'En ese precio'; }
    if (!n && f.temporadas.length) { f.temporadas = []; n = L.filtrar(catalogo, f).length; relajado = relajado ? 'En ese precio y época' : 'Para esa época'; }
    $('#buscar').value = ''; $('#orden').value = 'destacados'; $('#solo-disponibles').checked = false;
    $('#precio-min').value = f.min; $('#precio-max').value = f.max;
    $$('#filtros input[type=checkbox][data-campo]').forEach((i) => (i.checked = (i.dataset.campo === 'familias' && familias.includes(i.value))
      || (i.dataset.campo === 'temporadas' && f.temporadas.includes(i.value))));
    cerrar('#capa-quiz'); repintar();
    $('#catalogo').scrollIntoView({ behavior: 'smooth' });
    aviso(relajado ? `${relajado} no hay ninguno: te muestro los ${n} de ese olor, los más vendidos y gustados primero`
      : `${n} perfumes van contigo, los más vendidos y gustados primero`);
  }

  // ── Ventanas ────────────────────────────────────────────────────────────
  let antesDeAbrir = null;
  function abrir(sel) {
    if (!$$('.capa:not([hidden])').length) antesDeAbrir = document.activeElement;
    $(sel).hidden = false; document.body.classList.add('sin-scroll');
    const foco = $(sel).querySelector('[data-cerrar]'); if (foco) foco.focus({ preventScroll: true });
  }
  function cerrar(sel) {
    $(sel).hidden = true;
    if (sel === '#capa-ficha') { history.replaceState(null, '', location.pathname + location.search); document.title = C.nombre; }
    if (!$$('.capa:not([hidden])').length) { document.body.classList.remove('sin-scroll'); if (antesDeAbrir) antesDeAbrir.focus({ preventScroll: true }); }
  }
  const abrirFiltros = () => { $('#filtros').classList.add('abierto'); document.body.classList.add('sin-scroll'); };
  const cerrarFiltros = () => { $('#filtros').classList.remove('abierto'); if (!$$('.capa:not([hidden])').length) document.body.classList.remove('sin-scroll'); };

  function eventos() {
    let t;
    $('#buscar').addEventListener('input', (e) => { clearTimeout(t); t = setTimeout(() => { f.q = e.target.value.trim(); repintar(); }, 140); });
    $('#form-buscar').addEventListener('submit', (e) => { e.preventDefault(); f.q = $('#buscar').value.trim(); repintar(); $('#catalogo').scrollIntoView({ behavior: 'smooth' }); });
    $('#orden').addEventListener('change', (e) => { f.orden = e.target.value; repintar(); });
    $('#categorias').addEventListener('click', (e) => { const b = e.target.closest('[data-cat]'); if (b) { f.categoria = b.dataset.cat; repintar(); } });
    $('#tiras').addEventListener('click', (e) => {
      const b = e.target.closest('[data-familia]'); if (!b) return;
      const fa = b.dataset.familia;
      f.familias = f.familias.includes(fa) ? f.familias.filter((x) => x !== fa) : [...f.familias, fa];
      $$(`#f-familias input`).forEach((i) => (i.checked = f.familias.includes(i.value)));
      repintar(); $('#catalogo').scrollIntoView({ behavior: 'smooth' });
    });
    $('#filtros').addEventListener('change', (e) => {
      const el = e.target;
      if (el.dataset.campo) { const c = el.dataset.campo; f[c] = el.checked ? [...f[c], el.value] : f[c].filter((v) => v !== el.value); }
      if (el.id === 'solo-disponibles') f.soloDisponibles = el.checked;
      repintar();
    });
    $('#precio-min').addEventListener('input', (e) => { f.min = e.target.value; repintar(); });
    $('#precio-max').addEventListener('input', (e) => { f.max = e.target.value; repintar(); });
    $('#buscar-marca').addEventListener('input', (e) => {
      const q = L.norm(e.target.value);
      $$('#f-marcas .casilla').forEach((c) => (c.hidden = q && !c.dataset.texto.includes(q)));
    });
    const limpiar = () => {
      Object.assign(f, { q: '', categoria: 'todos', marcas: [], familias: [], temporadas: [], concentraciones: [], tamanos: [], min: '', max: '', soloDisponibles: false });
      $('#buscar').value = ''; $('#precio-min').value = ''; $('#precio-max').value = ''; $('#solo-disponibles').checked = false;
      $$('#filtros input[type=checkbox]').forEach((i) => (i.checked = false));
      repintar();
    };
    $('#limpiar').addEventListener('click', limpiar);
    $('#limpiar-vacio').addEventListener('click', limpiar);
    $('#activos').addEventListener('click', (e) => {
      const b = e.target.closest('[data-quitar]'); if (!b) return;
      const c = b.dataset.quitar, v = b.dataset.valor;
      if (c === 'q') { f.q = ''; $('#buscar').value = ''; }
      else if (c === 'precio') { f.min = f.max = ''; $('#precio-min').value = $('#precio-max').value = ''; }
      else if (c === 'disp') { f.soloDisponibles = false; $('#solo-disponibles').checked = false; }
      else { f[c] = f[c].filter((x) => x !== v); $$(`#filtros input[data-campo="${c}"]`).forEach((i) => { if (i.value === v) i.checked = false; }); }
      repintar();
    });
    $('#abrir-filtros').addEventListener('click', abrirFiltros);
    $('#cerrar-filtros').addEventListener('click', cerrarFiltros);
    $('#ver-resultados').addEventListener('click', cerrarFiltros);
    $('#mas').addEventListener('click', () => { visibles += POR_PAGINA; pintar(); });

    // Clics dentro del catálogo, la ficha y el carrito (un solo escuchador por zona).
    document.addEventListener('click', (e) => {
      const fav = e.target.closest('[data-fav]');
      if (fav) { alternarFav(fav.dataset.fav); return; }
      const ver = e.target.closest('[data-ver]'), ag = e.target.closest('[data-agregar]'), comp = e.target.closest('[data-compartir]');
      if (ag) { if (!ag.disabled) agregar(ag.dataset.agregar, ag.dataset.caja); return; }
      // El nombre es un enlace a la página propia del perfume (para Google y para abrir en otra pestaña);
      // un clic normal abre la ficha aquí mismo, sin salir de la tienda.
      if (ver) { if (ver.tagName === 'A' && (e.ctrlKey || e.metaKey || e.shiftKey)) return; e.preventDefault(); abrirFicha(ver.dataset.ver); return; }
      if (e.target.closest('[data-abrir-quiz]')) { $('#abrir-quiz').click(); return; }
      if (comp) {
        window.Contar && Contar('compartir', comp.dataset.compartir);
        const url = new URL('p/' + comp.dataset.compartir + '.html', location.href).href;
        (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => aviso('Enlace copiado'), () => prompt('Copia este enlace:', url));
      }
      const capa = e.target.closest('.capa');
      if (capa && (e.target === capa || e.target.closest('[data-cerrar]'))) cerrar('#' + capa.id);
    });
    $('#lineas-carrito').addEventListener('click', (e) => {
      const b = e.target.closest('button[data-c]'); if (!b) return;
      const l = carrito.find((x) => mismaLinea(x, b.dataset.id, b.dataset.caja)); if (!l) return;
      l.cantidad = Math.min(50, l.cantidad + +b.dataset.c);
      carrito = carrito.filter((x) => x.cantidad > 0); guardarCarrito(); pintarCarrito();
    });
    $('#abrir-carrito').addEventListener('click', () => { window.Contar && Contar('abrir_carrito', null, null, lineasValidas().length); abrir('#capa-carrito'); });
    $('#abrir-quiz').addEventListener('click', () => { window.Contar && Contar('quiz', 'abrió el test'); quiz.paso = 0; pintarQuiz(); abrir('#capa-quiz'); });
    $('#quiz-opciones').addEventListener('click', (e) => { const b = e.target.closest('[data-q]'); if (b) responderQuiz(b.dataset.q, b.dataset.v); });
    $('#quiz-atras').addEventListener('click', () => { quiz.paso = Math.max(0, quiz.paso - 1); pintarQuiz(); });
    $('#ir-pagar').addEventListener('click', () => { window.Contar && Contar('ir_pagar', null, null, lineasValidas().reduce((s, l) => s + l.cantidad * L.precioDe(l.p, l.caja), 0)); cerrar('#capa-carrito'); abrir('#capa-pedido'); });
    $('#form-pedido').addEventListener('submit', confirmar);
    // Enviar por WhatsApp NO vacía el carrito (27-nov): el cliente puede volver, cambiar algo o no haberlo mandado.
    $('#whatsapp-listo').addEventListener('click', () => { if (ultimoPedido) window.Contar && Contar('pedido_enviado', ultimoPedido.resumen, null, ultimoPedido.total); if (D.modo === 'whatsapp') setTimeout(() => cerrar('#capa-listo'), 400); });
    $('#vaciar-carrito').addEventListener('click', () => {
      if (!confirm('¿Quitar todos los perfumes de tu carrito?')) return;
      carrito = []; guardarCarrito(); pintarCarrito(); aviso('Carrito vacío');
    });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      const abiertas = $$('.capa:not([hidden])');
      if (abiertas.length) cerrar('#' + abiertas[abiertas.length - 1].id); else cerrarFiltros();
    });
    window.addEventListener('hashchange', () => { const m = location.hash.match(/^#p=(\d+)/); if (m) abrirFicha(m[1]); });
  }

  async function iniciar() {
    $('#aviso-demo').hidden = D.modo !== 'demo';
    document.title = C.nombre;
    $$('[data-nombre]').forEach((el) => (el.textContent = C.nombre));
    $('#lema').textContent = C.lema || '';
    pintarAvisoPromo();
    $('#anio').textContent = new Date().getFullYear();
    if (WA) {
      const consulta = waLink('Hola, tengo una consulta sobre un perfume.');
      $('#wa-flotante').href = consulta; $('#wa-flotante').hidden = false;
      $('#pie-whatsapp').href = consulta; $('#pie-whatsapp').hidden = false;
    }
    // Instagram (28-nov): la dirección ya viene escrita en index.html; aquí se sigue a config.js por si cambia la cuenta.
    const IG = String(C.instagram || '').replace(/^@/, '').trim();
    for (const el of [$('#ig-flotante'), $('#pie-instagram')]) {
      if (IG) { el.href = `https://www.instagram.com/${IG}/`; } else { el.hidden = true; }
    }
    if (IG) $('#pie-instagram').textContent = `Síguenos en Instagram @${IG}`;
    if (C.pagoEnLinea) $('#opcion-en-linea').hidden = false;
    $('#pie-precios').hidden = !C.preciosReferencia;
    $('#faq-precios').hidden = !C.preciosReferencia;
    eventos();
    try { catalogo = await D.perfumes(); }
    catch (err) { $('#rejilla').innerHTML = `<p class="error">No se pudo cargar el catálogo (${esc(err.message)}). Recarga la página en un momento.</p>`; return; }
    $('#total-catalogo').textContent = catalogo.length;
    armarTiras(); armarFiltros(); pintar(); pintarCarrito(); pintarVistos();
    const m = location.hash.match(/^#p=(\d+)/); if (m) abrirFicha(m[1]);
  }
  iniciar();
})();
