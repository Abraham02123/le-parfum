// Libreta de pedidos (1-dic, pedido del dueño: «una página como la de costos pero con los pedidos que nos han hecho…
// también fuera de la página web, en persona o directo por WhatsApp… poner cualquier perfume, y también perfumes que
// pudieran no estar en la base de datos… con el puro nombre dejar el pedido y que tengan la imagen… botones en cada
// pedido: lo tenemos pero aún no se paga, aún no lo tenemos pero nos va a llegar, no sabemos si lo podemos conseguir»).
//
// Dónde se guarda: pedidos.json en un repositorio PRIVADO de GitHub (config.repoPedidos), NO en el de la tienda, que
// es público: ahí quedarían a la vista de cualquiera los nombres y teléfonos de los clientes. Se lee y se guarda con la
// misma clave que precios.html (vive solo en el teléfono); la clave tiene que tener acceso a ese repositorio.
// Fotos: los perfumes de la lista (buscador_perfumes.json, 24.063) usan la foto de la tienda o la de la fuente
// (fimgs.net); los escritos a mano reciben una foto de Amazon que busca la computadora (datos/fotos_pedidos.py, cada
// 5 minutos dentro de reconstruir.sh), o una que se toma o sube desde el teléfono (fotos/ en el mismo repositorio).
// Cada perfume lleva SU estado (1-dic, «que se puedan agregar varios perfumes en un mismo pedido»: uno puede estar ya y
// otro venir en camino). El estado del pedido se calcula: el del perfume más atrasado (los cancelados no cuentan).
// Cada botón guarda en el momento: se baja la versión más reciente, se le aplica SOLO ese cambio y se sube; así dos
// teléfonos a la vez no se pisan.
(function () {
  'use strict';
  const C = window.TIENDA_CONFIG || {}, L = window.Logica;
  const REPO = C.repoPedidos || '', RAMA = C.ramaPedidos || 'main';
  const API = `https://api.github.com/repos/${REPO}/contents/`;
  const CLAVE = 'leparfum_github_token';
  const FIRMA = { name: 'Le Parfum', email: 'tienda@localhost' };
  // Los pasos de un pedido, en el orden en que suele ir. Los cinco primeros cuentan como «pendientes».
  const ESTADOS = [
    ['no_sabemos', '❓ No sabemos si lo conseguimos'],
    ['por_pedir', '📝 Sí se consigue · falta pedirlo'],
    ['en_camino', '🚚 No lo tenemos · ya viene en camino'],
    ['listo', '📦 Lo tenemos · falta que pague'],
    ['pagado', '💵 Pagado · falta entregar'],
    ['entregado', '✅ Entregado'],
    ['cancelado', '✖ Cancelado'],
  ];
  const NOMBRE_ESTADO = Object.fromEntries(ESTADOS);
  const PENDIENTES = ['no_sabemos', 'por_pedir', 'en_camino', 'listo', 'pagado'];
  const SIN_COBRAR = ['no_sabemos', 'por_pedir', 'en_camino', 'listo'];
  const ORIGENES = [['whatsapp', 'WhatsApp'], ['web', 'Página web'], ['persona', 'En persona'], ['instagram', 'Instagram'], ['otro', 'Otro']];
  const NOMBRE_ORIGEN = Object.fromEntries(ORIGENES);
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const num = (v) => { const n = L.pesos(v); return Number.isFinite(n) ? n : 0; };
  const dinero = (n) => L.dinero(Math.round(n || 0), C);
  const norm = (s) => L.norm(String(s || '')).replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();

  let datos = { version: 1, pedidos: [] }, permiso = false, filtro = 'pendientes';
  let tienda = new Map();      // id → perfume de precios.csv (precios de la tienda, si está visible y disponible)
  let indice = null;           // buscador_perfumes.json, se baja al abrir el formulario
  let editando = null;         // copia del pedido que está en el formulario
  const fotosRepo = new Map(); // ruta en el repositorio privado → imagen ya bajada (data:…)

  // ── GitHub ──
  function aBase64(s) {
    const b = typeof s === 'string' ? new TextEncoder().encode(s) : s; let r = '';
    for (let i = 0; i < b.length; i += 0x8000) r += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
    return btoa(r);
  }
  const deBase64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(String(s).replace(/\s/g, '')), (c) => c.charCodeAt(0)));
  const token = () => localStorage.getItem(CLAVE) || '';
  const cabeceras = () => ({ Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + token(), 'X-GitHub-Api-Version': '2022-11-28' });
  function errorGithub(s) {
    return { 401: 'la clave no es válida o caducó: crea una nueva en «Perfumes y precios» y pégala arriba',
      403: 'la clave no tiene permiso para guardar (en GitHub, «Contents» debe estar en «Read and write»)',
      404: 'tu clave todavía no puede abrir el archivo privado de pedidos: sigue los 4 pasos de arriba (marcar «le-parfum-pedidos» en tu clave)',
      409: 'otra persona guardó al mismo tiempo', 422: 'el archivo cambió mientras tanto' }[s] || 'GitHub respondió ' + s;
  }
  async function leer() {
    const r = await fetch(API + 'pedidos.json?ref=' + RAMA + '&t=' + Date.now(), { headers: cabeceras(), cache: 'no-store' });
    if (!r.ok) { const e = new Error(errorGithub(r.status)); e.status = r.status; throw e; }
    const j = await r.json();
    const d = JSON.parse(deBase64(j.content));
    if (!Array.isArray(d.pedidos)) d.pedidos = [];
    d.pedidos.forEach(normalizar);
    return { d, sha: j.sha };
  }
  async function subirArchivo(ruta, base64, mensaje, sha) {
    const cuerpo = { message: mensaje, content: base64, branch: RAMA, committer: FIRMA, author: FIRMA };
    if (sha) cuerpo.sha = sha;
    const r = await fetch(API + ruta, { method: 'PUT', headers: { ...cabeceras(), 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) });
    if (!r.ok) { const e = new Error(errorGithub(r.status)); e.status = r.status; throw e; }
    return r.json();
  }
  // Aplica UN cambio sobre la versión más reciente y la sube. «cambiar» recibe los datos recién bajados y los modifica.
  async function guardarCambio(cambiar, mensaje, intento = 1) {
    if (!permiso) { aviso('Para guardar hace falta la clave (arriba).', 'mal'); return false; }
    try {
      const { d, sha } = await leer();
      cambiar(d);
      await subirArchivo('pedidos.json', aBase64(JSON.stringify(d, null, 1) + '\n'), mensaje, sha);
      datos = d; pintar(); return true;
    } catch (e) {
      if ((e.status === 409 || e.status === 422) && intento < 4) return guardarCambio(cambiar, mensaje, intento + 1);
      aviso('No se guardó: ' + e.message + '. Vuelve a intentar.', 'mal'); return false;
    }
  }

  // ── Catálogo: precios de la tienda (precios.csv) y la lista grande de perfumes ──
  function partirCsv(t) {
    if (t.charCodeAt(0) === 0xFEFF) t = t.slice(1);
    const filas = []; let fila = [], campo = '', dentro = false;
    for (let i = 0; i < t.length; i++) {
      const c = t[i];
      if (dentro) { if (c !== '"') campo += c; else if (t[i + 1] === '"') { campo += '"'; i++; } else dentro = false; }
      else if (c === '"') dentro = true;
      else if (c === ',') { fila.push(campo); campo = ''; }
      else if (c === '\n' || c === '\r') { if (c === '\r' && t[i + 1] === '\n') i++; fila.push(campo); filas.push(fila); fila = []; campo = ''; }
      else campo += c;
    }
    if (campo !== '' || fila.length) { fila.push(campo); filas.push(fila); }
    return filas;
  }
  async function cargarTienda() {
    const r = await fetch((L.urlHoja(C.hojaCatalogo) || 'precios.csv') + '?t=' + Date.now(), { cache: 'no-store' });
    if (!r.ok) return;
    const [cab, ...filas] = partirCsv(await r.text());
    const i = (...n) => cab.findIndex((h) => n.includes(L.norm(h).trim().replace(/\s+/g, '_')));
    const k = { id: i('id'), marca: i('marca'), nombre: i('nombre'), sin: i('sin_caja', 'precio_sin_caja'), con: i('con_caja', 'precio_con_caja'),
      disp: i('disponible', 'disponibilidad'), vis: i('visible', 'mostrar') };
    for (const f of filas) {
      const id = String(f[k.id] || '').trim(); if (!id) continue;
      tienda.set(id, { id, marca: f[k.marca] || '', nombre: f[k.nombre] || '', sin: num(f[k.sin]), con: num(f[k.con]),
        disp: L.leerDisponible(f[k.disp]) || 'no', vis: !['no', '0', 'false', 'oculto', 'ocultar'].includes(L.norm(f[k.vis] || '').trim()) });
    }
  }
  async function cargarIndice() {
    if (indice) return indice;
    const r = await fetch('buscador_perfumes.json', { cache: 'no-cache' });
    if (!r.ok) throw new Error('no se pudo leer la lista de perfumes (' + r.status + ')');
    indice = (await r.json()).map((x) => ({ id: String(x[0]), marca: x[1], nombre: x[2], sin: x[5], con: x[6], texto: norm(x[1] + ' ' + x[2]) }));
    return indice;
  }
  let parecidos = null;   // «¿Quisiste decir…?» (1-dic): se prepara la primera vez que hace falta (~0,1 s)
  const buscarParecidos = (q) => (parecidos = parecidos || L.indiceParecidos(indice, (x) => x.texto))(q);
  const hayEnTienda = (id, caja) => { const p = tienda.get(String(id)); return !!p && p.vis && (p.disp === 'ambas' || p.disp === (caja === 'con' ? 'con_caja' : 'sin_caja')); };
  const sugInternet = new Map();   // id → {con, sin}: el precio sugerido de los perfumes traídos de internet (1-dic)
  function precioSugerido(id, caja) {
    const p = tienda.get(String(id));
    if (!p && sugInternet.has(String(id))) return sugInternet.get(String(id))[caja === 'con' ? 'con' : 'sin'] || 0;
    if (p && (caja === 'con' ? p.con : p.sin) > 0) return caja === 'con' ? p.con : p.sin;
    const x = indice && indice.find((y) => y.id === String(id));
    return x ? (caja === 'con' ? x.con : x.sin) || 0 : 0;
  }

  // ── Fotos ──
  // De la tienda (img/<id>.webp) si la hay; si no, la de la fuente; las escritas a mano, la que les puso la computadora
  // o el teléfono. Si una foto no carga, se prueba la siguiente (data-alt) y al final queda el recuadro «sin foto».
  function fotoHtml(it) {
    const fuente = (id) => `https://fimgs.net/mdimg/perfume/375x500.${encodeURIComponent(id)}.jpg`;
    if (it._fotoNueva) return `<img class="foto" src="${it._fotoNueva}" alt="">`;
    if (it.id) {
      // 2-dic: la guardada solo si está en la tienda (visible); un archivado casi nunca la tiene y su intento fallaba
      const guardada = tienda.get(String(it.id))?.vis;
      const primera = guardada ? `img/${encodeURIComponent(it.id)}.webp` : fuente(it.id);
      return `<img class="foto" src="${primera}" data-alt="${guardada ? fuente(it.id) : ''}" loading="lazy" alt="">`;
    }
    if (it.foto && it.foto.startsWith('fotos/')) {
      const ya = fotosRepo.get(it.foto);
      return ya ? `<img class="foto" src="${ya}" alt="">` : `<span class="sin-foto" data-repo="${esc(it.foto)}">cargando foto…</span>`;
    }
    if (it.foto && /^https:\/\//.test(it.foto)) return `<img class="foto" src="${esc(it.foto)}" loading="lazy" alt="">`;
    return `<span class="sin-foto">${it.foto_buscada ? 'sin foto' : 'buscando foto (≈5 min)'}</span>`;
  }
  document.addEventListener('error', (e) => {
    const im = e.target; if (!im.classList || !im.classList.contains('foto')) return;
    if (im.dataset.alt) { const a = im.dataset.alt; im.dataset.alt = ''; im.src = a; return; }
    const s = document.createElement('span'); s.className = 'sin-foto'; s.textContent = 'sin foto'; im.replaceWith(s);
  }, true);
  async function bajarFotosRepo() {
    for (const el of document.querySelectorAll('[data-repo]')) {
      const ruta = el.dataset.repo; if (fotosRepo.has(ruta)) continue;
      try {
        const r = await fetch(API + ruta.split('/').map(encodeURIComponent).join('/') + '?ref=' + RAMA, { headers: cabeceras() });
        if (!r.ok) continue;
        const j = await r.json(); fotosRepo.set(ruta, 'data:image/jpeg;base64,' + String(j.content).replace(/\s/g, ''));
        document.querySelectorAll(`[data-repo="${CSS.escape(ruta)}"]`).forEach((x) => { const im = document.createElement('img'); im.className = 'foto'; im.alt = ''; im.src = fotosRepo.get(ruta); x.replaceWith(im); });
      } catch (_) { /* sin conexión: queda el recuadro */ }
    }
  }
  // Foto desde el teléfono: se achica a 480 px antes de subirla (una foto de cámara pesa 3-5 MB; así pesa unos 40 KB).
  function achicar(archivo) {
    return new Promise((ok, mal) => {
      const im = new Image(), url = URL.createObjectURL(archivo);
      im.onload = () => {
        const lado = 480, f = Math.min(1, lado / Math.max(im.width, im.height));
        const cv = document.createElement('canvas'); cv.width = Math.round(im.width * f); cv.height = Math.round(im.height * f);
        cv.getContext('2d').drawImage(im, 0, 0, cv.width, cv.height); URL.revokeObjectURL(url);
        ok(cv.toDataURL('image/jpeg', 0.82));
      };
      im.onerror = () => { URL.revokeObjectURL(url); mal(new Error('no se pudo leer la foto')); };
      im.src = url;
    });
  }

  // ── Cuentas de un pedido ──
  const ORDEN = ESTADOS.map(([e]) => e);
  const nuevaK = () => Math.random().toString(36).slice(2, 9);
  // Pedidos guardados antes del 1-dic (estado solo del pedido): cada perfume hereda el del pedido. «k» = marca fija de
  // cada perfume, para que un botón cambie ESE perfume aunque alguien haya reordenado la lista entretanto.
  function normalizar(p) {
    for (const it of p.items || []) { if (!ORDEN.includes(it.estado)) it.estado = ORDEN.includes(p.estado) ? p.estado : 'no_sabemos'; if (!it.k) it.k = nuevaK(); }
    p.estado = estadoPedido(p);
    return p;
  }
  function estadoPedido(p) {
    const items = p.items || [], vivos = items.map((it) => it.estado || 'no_sabemos').filter((e) => e !== 'cancelado');
    if (!vivos.length) return items.length ? 'cancelado' : (p.estado || 'no_sabemos');
    return vivos.reduce((a, b) => (ORDEN.indexOf(a) <= ORDEN.indexOf(b) ? a : b));
  }
  const vivos = (p) => (p.items || []).filter((it) => it.estado !== 'cancelado');
  const valor = (it) => num(it.precio) * Math.max(1, +it.cantidad || 1);
  const subtotal = (p) => vivos(p).reduce((s, it) => s + valor(it), 0);
  const total = (p) => Math.max(0, subtotal(p) - num(p.descuento));
  // Falta cobrar = total − anticipo − lo de los perfumes ya pagados o entregados; 0 si ya no queda ninguno sin pagar.
  function porCobrar(p) {
    const v = vivos(p); if (!v.some((it) => SIN_COBRAR.includes(it.estado))) return 0;
    const pagado = v.filter((it) => !SIN_COBRAR.includes(it.estado)).reduce((s, it) => s + valor(it), 0);
    return Math.max(0, total(p) - num(p.anticipo) - pagado);
  }
  const tieneEstado = (p, e) => (p.items || []).some((it) => it.estado === e);
  const pendiente = (p) => (p.items || []).some((it) => PENDIENTES.includes(it.estado));
  const nuevoId = () => 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
  const fecha = (iso) => { try { return new Date(iso).toLocaleString('es-MX', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch (_) { return ''; } };
  function telWa(t) {
    let d = String(t || '').replace(/\D/g, '');
    if (d.length === 10) d = '52' + d;
    return d.length >= 11 ? d : '';
  }
  const listaPerfumes = (items) => items.map((it) => `${it.cantidad > 1 ? it.cantidad + ' × ' : ''}${[it.marca, it.nombre].filter(Boolean).join(' ')}`).join(', ');
  // Mensaje ya escrito para avisarle al cliente, según cómo va el pedido.
  function textoCliente(p) {
    const hola = `¡Hola${p.cliente ? ' ' + p.cliente.split(' ')[0] : ''}!`, v = vivos(p), resta = porCobrar(p);
    const grupos = ORDEN.map((e) => [e, v.filter((it) => it.estado === e)]).filter(([, xs]) => xs.length);
    if (grupos.length > 1) {   // perfumes en distinta situación: una línea por cada una
      const frase = { no_sabemos: 'Todavía estamos buscando', por_pedir: 'Sí los conseguimos y los vamos a pedir', en_camino: 'Ya vienen en camino',
        listo: 'Ya los tenemos', pagado: 'Ya pagados, falta entregarte', entregado: 'Ya entregados' };
      return `${hola} Así va tu pedido:\n` + grupos.map(([e, xs]) => `• ${frase[e]}: ${listaPerfumes(xs)}`).join('\n') + (resta ? `\nQuedan ${dinero(resta)} por pagar.` : '');
    }
    const que = listaPerfumes(v.length ? v : (p.items || []));
    return {
      no_sabemos: `${hola} Estamos buscando tu ${que}. En cuanto sepamos si lo conseguimos te avisamos.`,
      por_pedir: `${hola} Sí podemos conseguir tu ${que}. Lo pedimos y te avisamos cuando venga en camino.`,
      en_camino: `${hola} Tu ${que} ya viene en camino. Te avisamos en cuanto llegue.`,
      listo: `${hola} Ya tenemos tu ${que}. ${num(p.anticipo) > 0 ? `Quedan ${dinero(resta)} por pagar` : `El total es ${dinero(total(p))}`}. ¿Cuándo y dónde te lo entregamos?`,
      pagado: `${hola} Gracias por tu pago. ¿Cuándo y dónde te entregamos tu ${que}?`,
      entregado: `${hola} Gracias por tu compra. Esperamos que disfrutes tu ${que}.`,
      cancelado: `${hola} Quedó cancelado tu pedido de ${que}. Si lo quieres más adelante, aquí estamos.`,
    }[p.estado] || hola;
  }

  // ── Lista de pedidos ──
  function pintar() {
    const ps = datos.pedidos;
    const pend = ps.filter(pendiente);
    $('#resumen').innerHTML = `<div><b>${pend.length}</b><span>pendientes</span></div>
      <div><b>${esc(dinero(ps.reduce((s, p) => s + porCobrar(p), 0)))}</b><span>por cobrar</span></div>
      <div><b>${ps.reduce((s, p) => s + (p.items || []).filter((it) => it.estado === 'no_sabemos').length, 0)}</b><span>perfumes sin saber si se consiguen</span></div>`;
    const cuenta = (f) => ps.filter(f).length;
    // Un pedido aparece en cada grupo en el que tenga al menos un perfume.
    const chips = [['pendientes', 'Pendientes', cuenta(pendiente)],
      ...ESTADOS.map(([e, n]) => [e, n, cuenta((p) => tieneEstado(p, e))]), ['todos', 'Todos', ps.length]];
    $('#chips').innerHTML = chips.map(([v, n, c]) => `<button type="button" data-f="${v}" aria-pressed="${filtro === v}">${esc(n)} (${c})</button>`).join('');
    const q = norm($('#buscar').value);
    const lista = ps.filter((p) => (filtro === 'todos' ? true : filtro === 'pendientes' ? pendiente(p) : tieneEstado(p, filtro)))
      .filter((p) => !q || norm([p.cliente, p.telefono, p.notas, ...(p.items || []).map((it) => it.marca + ' ' + it.nombre)].join(' ')).includes(q))
      .sort((a, b) => String(b.creado).localeCompare(String(a.creado)));
    $('#lista').innerHTML = lista.length ? lista.map(tarjeta).join('')
      : `<p class="vacio">${ps.length ? 'Ningún pedido en este grupo.' : 'Todavía no hay pedidos. Toca «+ Nuevo pedido».'}</p>`;
    bajarFotosRepo();
  }
  // 2-dic: un perfume escrito a mano que la computadora no pudo identificar sin dudas trae sus opciones (candidatos);
  // con un toque se elige cuál es, queda con su número y entra solo a la lista (pedidos_a_base.py).
  function eligeHtml(it) {
    if (it.id || !(it.candidatos || []).length) return '';
    return `<div class="elige"><span>¿Cuál es? Tócalo y se guarda en tu lista:</span>${it.candidatos.map((c) => `<button type="button" class="btn btn-borde" data-a="elegir" data-k="${esc(it.k)}" data-fid="${esc(c.id)}">${esc(c.marca)} ${esc(c.nombre)}</button>`).join('')}</div>`;
  }
  function tarjeta(p) {
    const varios = (p.items || []).length > 1;
    const cuantos = ORDEN.map((e) => [e, (p.items || []).filter((it) => it.estado === e).length]).filter(([, n]) => n);
    const insignia = cuantos.length > 1 ? cuantos.map(([e, n]) => `${n} ${NOMBRE_ESTADO[e].split(' ')[0]}`).join(' · ') + ' — va según el más atrasado: ' + NOMBRE_ESTADO[p.estado] : NOMBRE_ESTADO[p.estado] || p.estado;
    const lineas = (p.items || []).map((it) => `<div class="linea">${fotoHtml(it)}<div class="que">${esc(it.nombre)}<small>${esc(it.marca || (it.id ? '' : 'escrito a mano'))}${it.caja ? ' · ' + (it.caja === 'con' ? 'con caja' : 'sin caja') : ''}${+it.cantidad > 1 ? ' · ' + it.cantidad + ' piezas' : ''}</small></div><span class="cuanto">${num(it.precio) ? esc(dinero(valor(it))) : 'sin precio'}</span>${varios ? `<select class="paso-item e-${esc(it.estado)}" data-k="${esc(it.k)}" aria-label="Cómo va ${esc(it.nombre)}">${ESTADOS.map(([e, n]) => `<option value="${e}"${it.estado === e ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select>` : ''}</div>${eligeHtml(it)}`).join('');
    const ult = (p.historial || []).slice(-1)[0];
    const tel = telWa(p.telefono);
    return `<article class="pedido e-${esc(p.estado)}" data-id="${esc(p.id)}">
      <header><h2>${esc(p.cliente || 'Sin nombre')}</h2><span class="cuando">${esc(fecha(p.creado))} · ${esc(NOMBRE_ORIGEN[p.origen] || 'Otro')}</span></header>
      <span class="insignia">${esc(insignia)}</span>
      ${lineas}
      <p class="cuentas"><span>Total <b>${esc(dinero(total(p)))}</b>${num(p.descuento) ? ` (descuento ${esc(dinero(num(p.descuento)))})` : ''}</span>${num(p.anticipo) ? `<span>Anticipo ${esc(dinero(num(p.anticipo)))}</span>` : ''}${porCobrar(p) ? `<span class="cobrar">Falta cobrar ${esc(dinero(porCobrar(p)))}</span>` : ''}</p>
      ${p.telefono ? `<p class="notas">Tel. ${esc(p.telefono)}</p>` : ''}${p.notas ? `<p class="notas">${esc(p.notas)}</p>` : ''}
      ${varios ? '<p class="pasos-titulo">Cambiar todos los perfumes del pedido a la vez:</p>' : ''}
      <div class="pasos">${ESTADOS.map(([e, n]) => `<button type="button" data-e="${e}" aria-pressed="${(p.items || []).length > 0 && (p.items || []).every((it) => it.estado === e)}">${esc(n)}</button>`).join('')}</div>
      <div class="acciones">
        ${tel ? `<a class="btn btn-whatsapp" href="https://wa.me/${tel}?text=${encodeURIComponent(textoCliente(p))}" target="_blank" rel="noopener">Avisarle por WhatsApp</a>` : ''}
        <button class="btn btn-borde" type="button" data-a="editar">Editar</button>
        <button class="btn btn-borde peligro" type="button" data-a="borrar">Borrar</button>
      </div>
      ${ult ? `<p class="historial">Último cambio: ${ult.perfume ? esc(ult.perfume) + ' → ' : ''}${esc(NOMBRE_ESTADO[ult.estado] || ult.estado)} · ${esc(fecha(ult.fecha))}</p>` : ''}
    </article>`;
  }
  $('#lista').addEventListener('change', async (e) => {
    const s = e.target.closest('.paso-item'); if (!s) return;
    const art = s.closest('.pedido'), id = art.dataset.id, k = s.dataset.k, est = s.value;
    const p = datos.pedidos.find((x) => x.id === id), it = p && (p.items || []).find((y) => y.k === k); if (!it) return;
    art.querySelectorAll('.pasos button, .paso-item').forEach((b) => { b.disabled = true; });
    const ok = await guardarCambio((d) => {
      const x = d.pedidos.find((y) => y.id === id); if (!x) throw new Error('ese pedido ya no existe (lo borró alguien más)');
      const y = (x.items || []).find((z) => z.k === k); if (!y) throw new Error('ese perfume ya no está en el pedido (lo editó alguien más)');
      y.estado = est; x.estado = estadoPedido(x); x.actualizado = new Date().toISOString();
      (x.historial = x.historial || []).push({ estado: est, fecha: x.actualizado, perfume: y.nombre });
    }, `Pedido de ${p.cliente || 'sin nombre'}: ${it.nombre} → ${NOMBRE_ESTADO[est]}`);
    if (ok) aviso(`✓ ${it.nombre}: ${NOMBRE_ESTADO[est]}.`, 'ok'); else pintar();
  });
  $('#chips').addEventListener('click', (e) => { const b = e.target.closest('[data-f]'); if (b) { filtro = b.dataset.f; pintar(); } });
  $('#buscar').addEventListener('input', pintar);
  $('#lista').addEventListener('click', async (e) => {
    const art = e.target.closest('.pedido'); if (!art) return;
    const id = art.dataset.id, p = datos.pedidos.find((x) => x.id === id); if (!p) return;
    const paso = e.target.closest('[data-e]');
    if (paso) {
      const est = paso.dataset.e; if ((p.items || []).every((it) => it.estado === est)) return;
      art.querySelectorAll('.pasos button, .paso-item').forEach((b) => { b.disabled = true; });
      const ok = await guardarCambio((d) => {
        const x = d.pedidos.find((y) => y.id === id); if (!x) throw new Error('ese pedido ya no existe (lo borró alguien más)');
        (x.items || []).forEach((it) => { it.estado = est; });
        x.estado = estadoPedido(x); x.actualizado = new Date().toISOString(); (x.historial = x.historial || []).push({ estado: est, fecha: x.actualizado });
      }, `Pedido de ${p.cliente || 'sin nombre'}: ${NOMBRE_ESTADO[est]}`);
      if (ok) aviso(`✓ ${p.cliente || 'Pedido'}: ${NOMBRE_ESTADO[est]}.`, 'ok');
      else pintar();
      return;
    }
    const a = e.target.closest('[data-a]'); if (!a) return;
    if (a.dataset.a === 'elegir') {
      const k = a.dataset.k, fid = a.dataset.fid;
      const c = ((p.items || []).find((it) => it.k === k)?.candidatos || []).find((x) => String(x.id) === fid); if (!c) return;
      a.disabled = true;
      const ok = await guardarCambio((d) => {
        const it = (d.pedidos.find((y) => y.id === id)?.items || []).find((y) => y.k === k);
        if (!it || it.id) throw new Error('ese perfume ya cambió (lo editó alguien más)');
        it.id = String(c.id); it.marca = c.marca; it.nombre = c.nombre;
        for (const x of ['en_lista', 'candidatos', 'base_id', 'base_nombre']) delete it[x];
      }, `Pedido de ${p.cliente || 'sin nombre'}: es ${c.marca} ${c.nombre}`);
      if (ok) aviso(`✓ Es ${c.marca} ${c.nombre}. En unos minutos queda en tu lista.`, 'ok');
      return;
    }
    if (a.dataset.a === 'editar') abrirForm(p);
    if (a.dataset.a === 'borrar') {
      if (!confirm(`¿Borrar el pedido de ${p.cliente || 'sin nombre'}?\n\nSi solo no se concretó, mejor márcalo «Cancelado»: así queda en la lista.`)) return;
      if (await guardarCambio((d) => { d.pedidos = d.pedidos.filter((y) => y.id !== id); }, `Pedido borrado: ${p.cliente || 'sin nombre'}`)) aviso('Pedido borrado.', 'info');
    }
  });

  // ── Formulario ──
  function abrirForm(p) {
    editando = p ? JSON.parse(JSON.stringify(p)) : { id: '', cliente: '', telefono: '', origen: 'whatsapp', estado: 'no_sabemos', items: [], descuento: 0, anticipo: 0, notas: '' };
    if (p) editando.items.forEach((it) => { it._tocado = true; });
    $('#form-titulo').textContent = p ? 'Editar pedido' : 'Nuevo pedido';
    $('#f-cliente').value = editando.cliente || ''; $('#f-telefono').value = editando.telefono || '';
    $('#f-origen').value = editando.origen || 'otro'; $('#f-estado').value = '';
    $('#f-descuento').value = num(editando.descuento) || ''; $('#f-anticipo').value = num(editando.anticipo) || ''; $('#f-notas').value = editando.notas || '';
    $('#f-buscar').value = ''; $('#f-resultados').innerHTML = ''; if (document.getElementById('f-internet')) document.getElementById('f-internet').innerHTML = ''; $('#f-mensaje').value = ''; $('#pegar').open = false;
    $('#form').hidden = false; $('#nuevo').hidden = true;
    pintarItems(); $('#form').scrollIntoView({ block: 'start', behavior: 'smooth' });
    cargarIndice().catch((e) => aviso(e.message, 'mal'));
  }
  function cerrarForm() { editando = null; $('#form').hidden = true; $('#nuevo').hidden = false; }
  // Estado sugerido de cada perfume nuevo: si está en la tienda y disponible en esa versión, «lo tenemos»; si no, «no
  // sabemos». En cuanto el dueño lo elige a mano (_tocado), se respeta.
  function sugerirEstado() {
    if (!editando) return;
    for (const it of editando.items) if (!it._tocado) it.estado = it.id && hayEnTienda(it.id, it.caja) ? 'listo' : 'no_sabemos';
  }
  function pintarItems() {
    $('#f-items').innerHTML = editando.items.length ? editando.items.map((it, i) => `<div class="item-form" data-i="${i}">${fotoHtml(it)}
      <div class="nombre">${esc(it.nombre)}<small>${esc(it.marca || 'escrito a mano: la foto la busca la computadora, o ponle una abajo')}${it.id ? (hayEnTienda(it.id, it.caja) ? ' · lo tienes' : ' · no lo tienes en la tienda') : ''}${it.en_lista && !tienda.get(String(it.base_id || it.id))?.vis ? ' · ya guardado en tu lista (archivado)' : ''}</small></div>
      <div class="ajustes">
        <label>Versión<select data-c="caja"><option value="con"${it.caja === 'con' ? ' selected' : ''}>con caja</option><option value="sin"${it.caja === 'sin' ? ' selected' : ''}>sin caja</option></select></label>
        <label>Piezas<input data-c="cantidad" inputmode="numeric" value="${esc(it.cantidad || 1)}"></label>
        <label>Precio c/u<input data-c="precio" inputmode="numeric" value="${num(it.precio) || ''}" placeholder="0"></label>
        <button type="button" class="quitar" data-quitar="${i}" aria-label="Quitar">×</button>
      </div>
      <label class="estado-item">Cómo va este perfume<select data-c="estado">${ESTADOS.map(([e, n]) => `<option value="${e}"${it.estado === e ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>
      ${it.id ? '' : `<button type="button" class="btn btn-borde foto-btn" data-foto="${i}">${it._fotoNueva || it.foto ? 'Cambiar la foto' : '📷 Tomar o subir una foto'}</button>`}
    </div>`).join('') : '<p class="notas">Todavía sin perfumes: búscalos abajo (puedes agregar varios) o pega el mensaje de WhatsApp.</p>';
    pintarTotal(); bajarFotosRepo();
  }
  function pintarTotal() {
    if (!editando) return;
    leerCamposForm();
    const sub = subtotal(editando), t = total(editando);
    $('#f-total').innerHTML = editando.items.length ? `Total <b>${esc(dinero(t))}</b>${num(editando.descuento) ? ` (de ${esc(dinero(sub))} menos el descuento)` : ''}${num(editando.anticipo) ? ` · falta cobrar ${esc(dinero(Math.max(0, t - num(editando.anticipo))))}` : ''}` : '';
  }
  function leerCamposForm() {
    Object.assign(editando, { cliente: $('#f-cliente').value.trim(), telefono: $('#f-telefono').value.trim(), origen: $('#f-origen').value,
      descuento: num($('#f-descuento').value), anticipo: num($('#f-anticipo').value), notas: $('#f-notas').value.trim() });
  }
  function agregarItem(it) {
    editando.items.push({ cantidad: 1, k: nuevaK(), ...it });
    sugerirEstado(); pintarItems();
    $('#f-buscar').value = ''; $('#f-resultados').innerHTML = '';
    const n = editando.items.length;
    aviso(`✓ Agregado: ${it.nombre}. Van ${n} perfume${n === 1 ? '' : 's'} en este pedido; para agregar otro, búscalo de nuevo.`, 'ok');
  }
  function buscarPerfume() {
    const texto = $('#f-buscar').value.trim(), q = norm(texto);
    if (q.length < 2) { $('#f-resultados').innerHTML = ''; return; }
    if (!indice) { $('#f-resultados').innerHTML = '<p class="notas">Cargando la lista de perfumes…</p>'; cargarIndice().then(buscarPerfume).catch((e) => aviso(e.message, 'mal')); return; }
    const palabras = q.split(' ');
    const coincide = (t) => palabras.every((w) => t.includes(w));
    // Primero los que están en la tienda, después el resto de la lista (ya viene de más a menos conocido).
    const deTienda = indice.filter((x) => tienda.has(x.id) && tienda.get(x.id).vis && coincide(x.texto));
    const resto = indice.filter((x) => !(tienda.has(x.id) && tienda.get(x.id).vis) && coincide(x.texto));
    let lista = [...deTienda, ...resto].slice(0, 12);
    // 1-dic: con pocos resultados, también los que se escriben casi igual (una letra cambiada: «channel blue» → Chanel Bleu).
    const exactos = new Set(lista.map((x) => x.id));
    if (lista.length < 5 && q.length >= 4) lista = lista.concat(buscarParecidos(q).filter((x) => !exactos.has(x.id)).slice(0, 12 - lista.length));
    $('#f-resultados').innerHTML = lista.map((x) => {
      const enT = tienda.has(x.id) && tienda.get(x.id).vis;
      return `<div class="res">${fotoHtml({ id: x.id })}<div class="que">${esc(x.nombre)}<small>${esc(x.marca)} · ${exactos.has(x.id) ? '' : '¿quisiste decir este? · '}${enT ? 'en tu tienda' : 'no está en tu tienda'} · con caja ${esc(dinero(precioSugerido(x.id, 'con')))} · sin caja ${esc(dinero(precioSugerido(x.id, 'sin')))}</small></div>
        <div class="botones"><button type="button" class="btn btn-tinta" data-add="${esc(x.id)}" data-caja="con">+ con caja</button><button type="button" class="btn btn-borde" data-add="${esc(x.id)}" data-caja="sin">+ sin caja</button></div></div>`;
    }).join('') + `<div class="libre">${lista.length ? '¿No es ninguno?' : 'No está en la lista.'} <button type="button" class="btn btn-borde" data-libre="1">Agregar «${esc(texto)}» tal como lo escribiste</button>${window.BuscarInternet ? `<button type="button" class="btn btn-tinta inet-boton" data-internet="1">🌐 Buscar «${esc(texto)}» en internet: ficha, precios y dónde lo venden</button>` : ''}</div>`;
    if (!lista.length) internetSolo(texto, buscarEnInternet);
  }
  // 1-dic: si la lista no tiene NADA parecido, se busca en internet solo, a los 2 s de dejar de escribir. Una vez por
  // texto y como mucho una cada 20 s, porque Amazon frena («vas muy rápido») si se le pide mucho seguido.
  let autoTimer = 0, autoUltimo = 0; const autoHechos = new Set();
  function internetSolo(texto, buscar) {
    clearTimeout(autoTimer);
    const q = norm(texto);
    if (!permiso || !window.BuscarInternet || q.length < 4 || autoHechos.has(q)) return;
    autoTimer = setTimeout(() => {
      if (norm($('#f-buscar').value) !== q || Date.now() - autoUltimo < 20000) return;
      autoHechos.add(q); autoUltimo = Date.now(); buscar(texto);
    }, 2000);
  }
  // ── Buscar en internet (1-dic): ficha de Fragrantica + precios de Liverpool y Amazon; los trae la computadora ──
  let inet = null;   // { texto, r } de la última búsqueda mostrada
  function cajaInternet() {
    let d = document.getElementById('f-internet');
    if (!d) { d = document.createElement('div'); d.id = 'f-internet'; d.className = 'resultados'; $('#f-resultados').insertAdjacentElement('afterend', d); }
    return d;
  }
  async function buscarEnInternet(texto) {
    if (!texto) return;
    if (!permiso) { aviso('Para buscar en internet hace falta la clave (arriba).', 'mal'); return; }
    const d = cajaInternet(); inet = null;
    d.innerHTML = '<p class="notas">Anotando la búsqueda…</p>';
    try {
      const r = await window.BuscarInternet.pedir(texto, (m) => { if (!inet) d.innerHTML = `<p class="notas">${esc(m)}</p>`; });
      inet = { texto, r };
      // Cada ficha con SU precio (1-dic: las reconocidas en productos de tienda traen el suyo); si no, el general.
      for (const f of r.fichas || []) { const sg = f.sugerido || r.sugerido; if (!f.ya_en_base && sg) sugInternet.set(String(f.fid), { con: sg.con, sin: sg.sin }); }
      d.innerHTML = window.BuscarInternet.html(r, texto, {
        botonesFicha: (f) => `<button type="button" class="btn btn-tinta" data-ificha="${f.fid}" data-caja="con">+ con caja</button><button type="button" class="btn btn-borde" data-ificha="${f.fid}" data-caja="sin">+ sin caja</button>`,
        botonSugerido: () => `<button type="button" class="btn btn-borde" data-isug="1">+ Agregar «${esc(texto)}» con este precio</button>`,
      });
    } catch (e) { d.innerHTML = `<p class="notas">No se pudo buscar en internet: ${esc(e.message)}</p>`; }
  }
  document.addEventListener('click', (e) => {
    if (!inet || !editando || !e.target.closest('#f-internet')) return;
    const b = e.target.closest('[data-ificha]'), s = e.target.closest('[data-isug]');
    if (b) {
      const f = (inet.r.fichas || []).find((x) => String(x.fid) === b.dataset.ificha); if (!f) return;
      const caja = b.dataset.caja, id = String(f.fid);
      // Si ya estaba en la lista grande manda el precio de la tienda o de la lista; si es nuevo, el sugerido de internet.
      agregarItem({ id, marca: f.marca, nombre: f.nombre, caja, precio: precioSugerido(id, caja) });
    }
    if (s && inet.r.sugerido) {
      // Sin ficha: entra como escrito a mano, con el precio sugerido y la foto de Amazon si la hay.
      const ofs = inet.r.ofertas || [], top = Math.max(0, ...ofs.map((x) => x.coincide || 0));
      const of = ofs.find((o) => o.foto && /^https:\/\//.test(o.foto) && (o.coincide || 0) >= top);
      agregarItem({ id: '', marca: '', nombre: inet.texto, caja: 'con', precio: inet.r.sugerido.con, ...(of ? { foto: of.foto, foto_de: 'amazon' } : {}) });
    }
    if (b || s) { cajaInternet().innerHTML = ''; inet = null; }
  });
  $('#f-buscar').addEventListener('input', buscarPerfume);
  $('#f-resultados').addEventListener('click', (e) => {
    const b = e.target.closest('[data-add]');
    if (b) {
      const x = indice.find((y) => y.id === b.dataset.add); if (!x) return;
      agregarItem({ id: x.id, marca: x.marca, nombre: x.nombre, caja: b.dataset.caja, precio: precioSugerido(x.id, b.dataset.caja) });
      return;
    }
    if (e.target.closest('[data-internet]')) { buscarEnInternet($('#f-buscar').value.trim()); return; }
    if (e.target.closest('[data-libre]')) {
      const texto = $('#f-buscar').value.trim(); if (!texto) return;
      agregarItem({ id: '', marca: '', nombre: texto, caja: 'con', precio: 0 });
      aviso(`Agregado «${texto}» tal como lo escribiste (van ${editando.items.length} en este pedido). Ponle el precio; la foto la busca la computadora en unos minutos (o tómala tú).`, 'info');
    }
  });
  $('#f-items').addEventListener('input', (e) => {
    const box = e.target.closest('.item-form'); if (!box) return;
    const it = editando.items[+box.dataset.i], c = e.target.dataset.c;
    if (c === 'cantidad') it.cantidad = Math.max(1, Math.min(50, parseInt(e.target.value, 10) || 1));
    if (c === 'precio') it.precio = num(e.target.value);
    pintarTotal();
  });
  $('#f-items').addEventListener('change', (e) => {
    const box = e.target.closest('.item-form'); if (!box) return;
    if (e.target.dataset.c === 'estado') { const x = editando.items[+box.dataset.i]; x.estado = e.target.value; x._tocado = true; return; }
    if (e.target.dataset.c !== 'caja') return;
    const it = editando.items[+box.dataset.i]; const antes = it.caja; it.caja = e.target.value;
    // Si el precio era el sugerido para la otra versión, se cambia al de esta; si lo escribieron a mano, se respeta.
    if (it.id && num(it.precio) === precioSugerido(it.id, antes)) it.precio = precioSugerido(it.id, it.caja);
    sugerirEstado(); pintarItems();
  });
  let fotoPara = -1;
  $('#f-items').addEventListener('click', (e) => {
    const q = e.target.closest('[data-quitar]');
    if (q) { editando.items.splice(+q.dataset.quitar, 1); sugerirEstado(); pintarItems(); return; }
    const f = e.target.closest('[data-foto]');
    if (f) { fotoPara = +f.dataset.foto; $('#f-archivo').value = ''; $('#f-archivo').click(); }
  });
  $('#f-archivo').addEventListener('change', async () => {
    const a = $('#f-archivo').files[0]; if (!a || fotoPara < 0 || !editando.items[fotoPara]) return;
    try { editando.items[fotoPara]._fotoNueva = await achicar(a); pintarItems(); } catch (e) { aviso(e.message, 'mal'); }
  });
  ['#f-descuento', '#f-anticipo'].forEach((s) => $(s).addEventListener('input', pintarTotal));
  // «Poner todos los perfumes en…»: cambia todos los del formulario y vuelve a quedar en blanco.
  $('#f-estado').addEventListener('change', () => {
    const v = $('#f-estado').value; if (!v || !editando) return;
    editando.items.forEach((it) => { it.estado = v; it._tocado = true; }); $('#f-estado').value = ''; pintarItems();
  });

  // Mensaje que manda la tienda por WhatsApp (tienda.js, textoWhatsApp):
  //   «- 2 × Marca · Nombre, con caja: $2,400 (no disponible ahora: …)» · «Total: $2,160» · «Nombre: Ana».
  $('#leer-mensaje').addEventListener('click', async () => {
    const t = $('#f-mensaje').value; if (!t.trim()) { aviso('Pega primero el mensaje.', 'info'); return; }
    try { await cargarIndice(); } catch (e) { aviso(e.message, 'mal'); return; }
    let leidos = 0, sinEncontrar = 0;
    for (const lin of t.split(/\r?\n/)) {
      const m = lin.match(/^\s*-\s*(\d+)\s*[×x]\s*(.+?)\s*·\s*(.+?),\s*(con|sin)\s+caja\s*:\s*\$?\s*([\d.,]+)/i);
      if (!m) continue;
      const cant = Math.max(1, +m[1]), marca = m[2].trim(), nombre = m[3].trim(), caja = m[4].toLowerCase();
      const unit = Math.round(num(m[5]) / cant);
      const nm = norm(marca), nn = norm(nombre);
      const x = [...tienda.values()].find((p) => norm(p.marca) === nm && norm(p.nombre) === nn) || indice.find((p) => norm(p.marca) === nm && norm(p.nombre) === nn);
      if (!x) sinEncontrar++;
      editando.items.push({ id: x ? x.id : '', marca: x ? x.marca : marca, nombre: x ? x.nombre : nombre, caja, cantidad: cant, precio: unit, k: nuevaK() });
      leidos++;
    }
    const cli = t.match(/^\s*Nombre:\s*(.+)$/mi); if (cli && !$('#f-cliente').value) $('#f-cliente').value = cli[1].trim();
    const pago = t.match(/^\s*Prefiero pagar con:\s*(.+)$/mi), com = t.match(/^\s*Comentarios:\s*(.+)$/mi);
    const extra = [pago && 'Pago: ' + pago[1].trim(), com && com[1].trim()].filter(Boolean).join('\n');
    if (extra) $('#f-notas').value = [$('#f-notas').value.trim(), extra].filter(Boolean).join('\n');
    $('#f-origen').value = 'web';
    const tot = t.match(/^\s*Total:\s*\$?\s*([\d.,]+)/mi);
    leerCamposForm();
    if (tot) { const dif = subtotal(editando) - num(tot[1]); if (dif > 0) { editando.descuento = dif; $('#f-descuento').value = dif; } }
    sugerirEstado(); pintarItems();
    aviso(leidos ? `Leí ${leidos} perfume${leidos === 1 ? '' : 's'} del mensaje${sinEncontrar ? ` (${sinEncontrar} no estaba${sinEncontrar === 1 ? '' : 'n'} en la lista: quedan como escritos a mano)` : ''}. Revisa y toca «Guardar pedido».`
      : 'No encontré perfumes en el mensaje. Tiene que ser el que manda la página («Hola, quiero hacer este pedido: …»).', leidos ? 'ok' : 'mal');
    if (leidos) $('#pegar').open = false;
  });

  $('#nuevo').addEventListener('click', () => abrirForm(null));
  $('#f-cancelar').addEventListener('click', cerrarForm);
  $('#f-guardar').addEventListener('click', async () => {
    leerCamposForm();
    if (!editando.items.length) { aviso('Agrega al menos un perfume.', 'info'); return; }
    if (!editando.cliente && !editando.telefono && !confirm('¿Guardar el pedido sin nombre ni teléfono del cliente?')) return;
    const b = $('#f-guardar'); b.disabled = true; b.textContent = 'Guardando…';
    try {
      const ahora = new Date().toISOString(), p = JSON.parse(JSON.stringify(editando));
      p.items.forEach((it) => { delete it._tocado; if (!it.k) it.k = nuevaK(); if (!ORDEN.includes(it.estado)) it.estado = 'no_sabemos'; });
      p.estado = estadoPedido(p);
      if (!p.id) { p.id = nuevoId(); p.creado = ahora; p.historial = [{ estado: p.estado, fecha: ahora }]; }
      else {
        const viejo = datos.pedidos.find((x) => x.id === p.id);
        for (const it of p.items) {
          const v = viejo && (viejo.items || []).find((y) => y.k === it.k);
          if (v && v.estado !== it.estado) (p.historial = p.historial || []).push({ estado: it.estado, fecha: ahora, perfume: it.nombre });
        }
      }
      p.actualizado = ahora;
      // Fotos tomadas en el teléfono: se suben primero como archivos aparte (fotos/<pedido>_<n>.jpg).
      for (let i = 0; i < p.items.length; i++) {
        const it = p.items[i];
        if (it._fotoNueva) {
          const ruta = `fotos/${p.id}_${i}_${Date.now().toString(36)}.jpg`;
          await subirArchivo(ruta, it._fotoNueva.split(',')[1], `Foto de pedido: ${it.nombre}`);
          fotosRepo.set(ruta, it._fotoNueva); it.foto = ruta; it.foto_de = 'telefono'; it.foto_buscada = true;
        }
        delete it._fotoNueva;
        it.cantidad = Math.max(1, +it.cantidad || 1); it.precio = num(it.precio);
      }
      const ok = await guardarCambio((d) => {
        const i = d.pedidos.findIndex((x) => x.id === p.id);
        if (i >= 0) {
          // La foto que la computadora le haya puesto mientras se editaba no se pierde.
          const viejo = d.pedidos[i];
          for (const it of p.items) {
            // 1-dic: la marca «ya está en tu lista» que pone la computadora (pedidos_a_base.py) no se pierde.
            const m = (viejo.items || []).find((y) => y.k === it.k && 'en_lista' in y && String(y.id || '') === String(it.id || '') && y.nombre === it.nombre);
            if (m && !('en_lista' in it)) for (const c of ['en_lista', 'base_id', 'base_nombre', 'candidatos']) if (c in m) it[c] = m[c];
            if (it.id || it.foto) continue;
            const v = (viejo.items || []).find((y) => !y.id && y.nombre === it.nombre && (y.foto || y.foto_buscada));
            if (v) Object.assign(it, { foto: v.foto, foto_de: v.foto_de, foto_buscada: v.foto_buscada });
          }
          d.pedidos[i] = p;
        } else d.pedidos.push(p);
      }, `Pedido de ${p.cliente || 'sin nombre'}: ${p.items.length} perfume${p.items.length === 1 ? '' : 's'}`);
      if (ok) { cerrarForm(); aviso(`✓ Pedido de ${p.cliente || 'sin nombre'} guardado.`, 'ok'); filtro = pendiente(p) ? 'pendientes' : p.estado; pintar(); }
    } catch (e) { aviso('No se guardó: ' + e.message, 'mal'); }
    b.disabled = false; b.textContent = 'Guardar pedido';
  });
  window.addEventListener('beforeunload', (e) => { if (editando && editando.items.length) { e.preventDefault(); e.returnValue = ''; } });

  function aviso(texto, tipo) { const m = $('#mensaje'); m.hidden = !texto; m.className = 'mensaje ' + (tipo || 'info'); m.textContent = texto || ''; if (texto) m.scrollIntoView({ block: 'nearest' }); }
  function marcarClave(ok, motivo) {
    const e = $('#estado-clave');
    e.className = 'estado-clave' + (ok === true ? ' ok' : ok === false ? ' mal' : '');
    e.textContent = ok === true ? '✓ Clave lista en este teléfono.' : ok === false ? 'No se pueden ver los pedidos: ' + motivo + '.' : 'Pega tu clave arriba para ver y guardar los pedidos.';
    $('#titulo-clave').textContent = ok === true ? 'Clave (ya puesta)' : 'Clave para ver y guardar pedidos';
    $('#caja-clave').open = ok !== true;
  }

  async function cargar() {
    $('#app').hidden = true; permiso = false;
    if (!token()) { marcarClave(null); return; }
    try {
      const { d } = await leer(); datos = d; permiso = true; marcarClave(true); $('#app').hidden = false; pintar();
    } catch (e) { marcarClave(false, e.message); }
  }
  $('#guardar-clave').addEventListener('click', async () => {
    const v = $('#token').value.trim(); if (!v) { aviso('Pega primero tu clave de GitHub.', 'info'); return; }
    localStorage.setItem(CLAVE, v); $('#token').value = ''; aviso(''); await cargar();
  });
  $('#olvidar-clave').addEventListener('click', () => { localStorage.removeItem(CLAVE); cargar(); aviso('Clave borrada de este teléfono.', 'info'); });

  $('#f-origen').innerHTML = ORIGENES.map(([v, n]) => `<option value="${v}">${n}</option>`).join('');
  $('#f-estado').innerHTML = '<option value="">— elegir —</option>' + ESTADOS.map(([v, n]) => `<option value="${v}">${n}</option>`).join('');
  if (!REPO) { aviso('Falta «repoPedidos» en config.js: sin eso no se sabe dónde están los pedidos.', 'mal'); return; }
  cargarTienda().catch(() => {}).then(cargar);
  // 1-dic: la lista de 24.063 perfumes se baja de una vez al abrir la página, no al tocar «Nuevo pedido»: la primera
  // búsqueda ya no espera la descarga.
  cargarIndice().catch(() => {});
})();
