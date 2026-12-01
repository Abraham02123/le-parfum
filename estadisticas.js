// Estadísticas de la tienda (1-dic). Pide al contador de Cloudflare (contador/worker.js) las filas del periodo, con la
// clave de GitHub de los dueños, y las cuenta aquí mismo en el teléfono. Nada de esto se guarda en la tienda pública.
(() => {
  'use strict';
  const C = window.TIENDA_CONFIG || {};
  const URL_CONTADOR = (C.contadorUrl || '').replace(/\/$/, '');
  const CLAVE = 'leparfum_github_token';
  const ZONA = 'America/Monterrey';
  const DIA = 864e5;
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const num = (n) => Math.round(n).toLocaleString('es-MX');
  const dinero = (n) => '$' + Math.round(n || 0).toLocaleString('es-MX');
  const token = () => localStorage.getItem(CLAVE) || '';
  const fDia = new Intl.DateTimeFormat('en-CA', { timeZone: ZONA, year: 'numeric', month: '2-digit', day: '2-digit' });
  const fHora = new Intl.DateTimeFormat('en-US', { timeZone: ZONA, hour: 'numeric', hourCycle: 'h23' });
  const fCorta = new Intl.DateTimeFormat('es-MX', { timeZone: ZONA, day: 'numeric', month: 'short' });
  const fLarga = new Intl.DateTimeFormat('es-MX', { timeZone: ZONA, weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
  const diaDe = (ts) => fDia.format(ts);
  const horaDe = (ts) => +fHora.format(ts) % 24;

  let filas = [], rango = '7', sesionesVisibles = 15;

  function aviso(t, mal) { const m = $('#mensaje'); m.hidden = !t; m.textContent = t || ''; m.className = 'mensaje' + (mal ? ' mal' : ''); }
  function marcarClave(ok, texto) { const e = $('#estado-clave'); e.className = 'estado-clave' + (ok ? ' ok' : ok === false ? ' mal' : ''); e.textContent = texto; }

  async function cargar() {
    $('#app').hidden = true;
    if (!URL_CONTADOR) { marcarClave(null, ''); aviso('El contador todavía no está encendido: falta publicarlo en Cloudflare (ver LEEME.md §Estadísticas).'); return; }
    if (!token()) { $('#caja-clave').open = true; marcarClave(false, 'Falta la clave en este teléfono.'); return; }
    aviso('Cargando…');
    // «Hoy» y «7 días» se cuentan por días de Monterrey: se piden 1 día de más y se recortan aquí.
    const desde = rango === 'todo' ? 0 : Date.now() - ((rango === 'hoy' ? 1 : +rango) + 1) * DIA;
    let r;
    try {
      r = await fetch(`${URL_CONTADOR}/resumen?desde=${desde}`, { headers: { Authorization: `Bearer ${token()}` } });
    } catch { aviso('No se pudo conectar con el contador. Revisa el internet y vuelve a abrir la página.', true); return; }
    if (r.status === 401) { $('#caja-clave').open = true; marcarClave(false, 'La clave no sirve o no puede abrir «le-parfum-pedidos» (la misma revisión que en Pedidos).'); aviso(''); return; }
    if (!r.ok) { aviso(`El contador respondió con un error (${r.status}).`, true); return; }
    const j = await r.json();
    const col = Object.fromEntries(j.columnas.map((c, i) => [c, i]));
    filas = j.filas.map((f) => Object.fromEntries(Object.entries(col).map(([c, i]) => [c, f[i]])));
    const dias = rango === 'hoy' ? 1 : rango === 'todo' ? Infinity : +rango;
    if (dias !== Infinity) {
      const validos = new Set(Array.from({ length: dias }, (_, i) => diaDe(Date.now() - i * DIA)));
      filas = filas.filter((f) => validos.has(diaDe(f.ts)));
    }
    marcarClave(true, '✓ Clave lista');
    $('#caja-clave').open = false;
    aviso(j.cortado ? 'Hay demasiadas filas en este periodo: se muestran las primeras 100.000. Elige un periodo más corto.' : '');
    $('#pie').textContent = `Guardado en total: ${num(j.total_guardado)} acciones${j.primero ? `, desde el ${fLarga.format(j.primero)}` : ''}.`;
    $('#app').hidden = false;
    sesionesVisibles = 15;
    pintar();
  }

  // ── Cuentas ────────────────────────────────────────────────────────────────
  const unicos = (fs, c) => new Set(fs.map((f) => f[c]).filter(Boolean)).size;
  const de = (...tipos) => filas.filter((f) => tipos.includes(f.tipo));
  const idDePagina = (p) => (/\/p\/([^/]+)\.html$/.exec(p || '') || [])[1];
  // Un perfume visto: la ficha dentro de la tienda, o su página propia (/p/<id>.html, que se cuenta como visita).
  function vistasDePerfume() {
    const nombres = {};
    for (const f of de('ficha', 'carrito')) if (f.tipo === 'ficha' && f.extra) nombres[f.extra] = f.dato;
    return filas.filter((f) => f.tipo === 'ficha' || (f.tipo === 'visita' && idDePagina(f.pagina)))
      .map((f) => {
        if (f.tipo === 'ficha') return { ...f, clave: f.extra || f.dato };
        const id = idDePagina(f.pagina);
        return { ...f, clave: id, dato: nombres[id] || String(f.dato || '').split(' · ')[0] };
      });
  }

  // Cuántas personas distintas (no cuántas veces) por cada valor; el nombre que se ve es el último usado.
  function ranking(fs, clave = (f) => f.dato, nombre = (f) => f.dato) {
    const m = new Map();
    for (const f of fs) {
      const k = clave(f); if (k == null || k === '') continue;
      const kk = String(k).toLowerCase();
      if (!m.has(kk)) m.set(kk, { nombre: nombre(f), veces: 0, personas: new Set() });
      const x = m.get(kk); x.veces++; x.personas.add(f.visitante); x.nombre = nombre(f) || x.nombre;
    }
    return [...m.values()].map((x) => ({ nombre: x.nombre, veces: x.veces, personas: x.personas.size }))
      .sort((a, b) => b.personas - a.personas || b.veces - a.veces);
  }

  function barras(sel, lista, { tope = 10, unidad = 'personas' } = {}) {
    const el = $(sel);
    if (!lista.length) { el.innerHTML = '<li class="vacio-lista">Todavía nada en este periodo.</li>'; return; }
    const max = Math.max(...lista.map((x) => x.personas));
    el.innerHTML = lista.slice(0, tope).map((x) => {
      const otra = x.veces !== x.personas ? ` <small>(${num(x.veces)} veces)</small>` : '';
      return `<li><span class="nom" title="${esc(x.nombre)}">${esc(x.nombre)}</span>
        <span class="num">${num(x.personas)} ${x.personas === 1 ? unidad.replace(/s$/, '') : unidad}${otra}</span>
        <span class="pista"><i style="width:${(100 * x.personas / max).toFixed(1)}%"></i></span></li>`;
    }).join('') + (lista.length > tope ? `<li class="vacio-lista">y ${lista.length - tope} más</li>` : '');
  }

  function columnas(sel, valores, etiquetas, lectura, lecturaSel) {
    const max = Math.max(1, ...valores);
    $(sel).innerHTML = `<span class="tope">${num(max)}</span>` + valores.map((v, i) =>
      `<button type="button" class="${v ? '' : 'cero'}" data-i="${i}" aria-label="${esc(etiquetas[i])}: ${num(v)}"><i style="height:${(100 * v / max).toFixed(1)}%"></i></button>`).join('');
    $(sel).onclick = $(sel).onpointerover = (e) => {
      const b = e.target.closest('button'); if (!b) return;
      $(sel).querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', x === b));
      $(lecturaSel).textContent = lectura(+b.dataset.i);
    };
    $(lecturaSel).textContent = '';
  }

  function pintar() {
    const visitas = de('visita');
    const personas = unicos(filas, 'visitante');
    const porPersonaDias = new Map();
    for (const f of filas) { if (!porPersonaDias.has(f.visitante)) porPersonaDias.set(f.visitante, new Set()); porPersonaDias.get(f.visitante).add(diaDe(f.ts)); }
    const regresan = [...porPersonaDias.values()].filter((s) => s.size > 1).length;
    const enviados = de('pedido_enviado');
    const vistos = vistasDePerfume();
    const fichas = [
      [num(personas), 'personas distintas'],
      [num(unicos(filas, 'sesion')), 'visitas (cada vez que abren la tienda)'],
      [num(regresan), 'regresaron otro día'],
      [num(vistos.length), 'perfumes abiertos'],
      [num(de('carrito').length), 'agregados al carrito'],
      [`${num(enviados.length)} · ${dinero(enviados.reduce((s, f) => s + (f.valor || 0), 0))}`, 'pedidos a WhatsApp y su total'],
    ];
    $('#fichas').innerHTML = fichas.map(([b, s]) => `<div><b>${esc(b)}</b><span>${esc(s)}</span></div>`).join('');

    // Embudo: personas distintas que llegaron a cada paso.
    const quien = (fs) => new Set(fs.map((f) => f.visitante));
    const pasos = [
      ['Entraron a la tienda', quien(visitas)],
      ['Abrieron al menos un perfume', quien(vistos)],
      ['Agregaron algo al carrito', quien(de('carrito'))],
      ['Fueron a pagar', quien(de('ir_pagar'))],
      ['Armaron el pedido', quien(de('pedido'))],
      ['Lo mandaron por WhatsApp', quien(enviados)],
    ];
    const base = Math.max(1, pasos[0][1].size);
    $('#embudo').innerHTML = pasos.map(([t, s]) => `<li><span class="nom">${t}</span><span class="num">${num(s.size)} <small>(${Math.round(100 * s.size / base)} %)</small></span>
      <span class="pista"><i style="width:${(100 * s.size / base).toFixed(1)}%"></i></span></li>`).join('');

    // Personas por día (los últimos días del periodo; «desde el inicio» muestra todos).
    const nDias = rango === 'hoy' ? 1 : rango === 'todo'
      ? Math.max(1, Math.ceil((Date.now() - Math.min(Date.now(), ...filas.map((f) => f.ts))) / DIA) + 1) : +rango;
    const listaDias = Array.from({ length: nDias }, (_, i) => Date.now() - (nDias - 1 - i) * DIA);
    const claves = listaDias.map(diaDe);
    const porDia = claves.map((k) => new Set(filas.filter((f) => diaDe(f.ts) === k).map((f) => f.visitante)).size);
    const etDias = listaDias.map((t) => fCorta.format(t));
    if (rango === 'hoy') {
      $('#titulo-dias').textContent = 'Personas por hora, hoy';
      const hoyH = Array.from({ length: 24 }, (_, h) => new Set(filas.filter((f) => horaDe(f.ts) === h).map((f) => f.visitante)).size);
      columnas('#dias', hoyH, hoyH.map((_, h) => `${h}:00`), (i) => `${i}:00 a ${i}:59 — ${num(hoyH[i])} ${hoyH[i] === 1 ? 'persona' : 'personas'}`, '#dias-lectura');
      $('#dias-ejes').innerHTML = '<span>0 h</span><span>12 h</span><span>23 h</span>';
    } else {
      $('#titulo-dias').textContent = 'Personas por día';
      columnas('#dias', porDia, etDias, (i) => `${etDias[i]} — ${num(porDia[i])} ${porDia[i] === 1 ? 'persona' : 'personas'}`, '#dias-lectura');
      $('#dias-ejes').innerHTML = `<span>${esc(etDias[0])}</span><span>${esc(etDias[etDias.length - 1])}</span>`;
    }
    // A qué hora entran: visitas (no personas) por hora del día, juntando todos los días del periodo.
    const porHora = Array.from({ length: 24 }, () => 0);
    for (const f of visitas) porHora[horaDe(f.ts)]++;
    columnas('#horas', porHora, porHora.map((_, h) => `${h}:00`), (i) => `${i}:00 a ${i}:59 — ${num(porHora[i])} ${porHora[i] === 1 ? 'página abierta' : 'páginas abiertas'}`, '#horas-lectura');

    // Pedidos mandados
    $('#pedidos').innerHTML = enviados.length ? `<ul class="barras">${enviados.slice().reverse().slice(0, 30).map((f) =>
      `<li><span class="nom" style="white-space:normal">${esc(f.dato || 'pedido')}</span><span class="num">${dinero(f.valor)}</span>
       <span class="vacio-lista" style="grid-column:1/-1;margin:0">${esc(fLarga.format(f.ts))}${f.ciudad ? ' · ' + esc(f.ciudad) : ''}</span></li>`).join('')}</ul>`
      : '<p class="vacio-lista">Todavía nada en este periodo.</p>';

    barras('#top-ficha', ranking(vistos, (f) => f.clave));
    barras('#top-carrito', ranking(de('carrito'), (f) => f.dato));
    barras('#top-busqueda', ranking(de('busqueda'), (f) => f.dato.trim()));
    barras('#top-sin', ranking(de('busqueda').filter((f) => f.valor === 0), (f) => f.dato.trim()));
    barras('#top-origen', ranking(visitas.filter((f) => f.origen && f.origen !== 'Misma tienda'), (f) => f.origen, (f) => f.origen));
    barras('#top-ciudad', ranking(visitas, (f) => f.ciudad && `${f.ciudad}|${f.region}`, (f) => [f.ciudad, f.region !== f.ciudad && f.region, f.pais !== 'MX' && f.pais].filter(Boolean).join(', ')));
    barras('#top-aparato', ranking(visitas, (f) => f.dispositivo, (f) => f.dispositivo));
    barras('#top-navegador', ranking(visitas, (f) => f.navegador, (f) => f.navegador));
    barras('#top-filtro', ranking(de('filtro')));
    barras('#top-quiz', ranking(de('quiz'), (f) => `${f.dato}|${f.extra || ''}`, (f) => f.dato === 'abrió el test' ? 'Abrieron el test' : `${{ categoria: 'Para quién', olor: 'Olor', temporada: 'Temporada', precio: 'Presupuesto' }[f.dato] || f.dato}: ${f.extra || ''}`));
    barras('#top-favorito', ranking(de('favorito').filter((f) => f.extra !== 'quitado')));
    barras('#top-contacto', ranking(de('contacto')));
    pintarSesiones();
  }

  // ── Lo que hizo cada visita, en orden ─────────────────────────────────────────
  const QUE = {
    visita: (f) => idDePagina(f.pagina) ? `Abrió la página de ${String(f.dato || '').split(' · ')[0]}` : `Entró a la tienda`,
    ficha: (f) => `Vio ${f.dato}`,
    busqueda: (f) => `Buscó «${f.dato}» (${f.valor === 0 ? 'sin resultados' : `${num(f.valor)} resultados`})`,
    filtro: (f) => `Filtró: ${f.dato}`,
    carrito: (f) => `Agregó al carrito ${f.dato}, ${f.extra} (${dinero(f.valor)})`,
    abrir_carrito: (f) => `Abrió el carrito (${num(f.valor || 0)} ${f.valor === 1 ? 'perfume' : 'perfumes'})`,
    ir_pagar: (f) => `Fue a pagar (${dinero(f.valor)})`,
    pedido: (f) => `Armó el pedido: ${f.dato} — ${dinero(f.valor)}`,
    pedido_enviado: (f) => `<span class="pedido-ok">Tocó «Enviar por WhatsApp» — ${dinero(f.valor)}</span>`,
    quiz: (f) => f.dato === 'abrió el test' ? 'Abrió el test' : `Test: ${f.dato} → ${f.extra}`,
    favorito: (f) => `${f.extra === 'quitado' ? 'Quitó de' : 'Guardó en'} favoritos ${f.dato}`,
    compartir: (f) => `Copió el enlace de un perfume`,
    contacto: (f) => `Tocó ${f.dato}`,
  };
  function pintarSesiones() {
    const ses = new Map();
    for (const f of filas) { if (!ses.has(f.sesion)) ses.set(f.sesion, []); ses.get(f.sesion).push(f); }
    const lista = [...ses.values()].sort((a, b) => b[b.length - 1].ts - a[a.length - 1].ts);
    const visitasPorPersona = new Map();
    for (const fs of ses.values()) visitasPorPersona.set(fs[0].visitante, (visitasPorPersona.get(fs[0].visitante) || 0) + 1);
    $('#sesiones').innerHTML = lista.slice(0, sesionesVisibles).map((fs) => {
      const v = fs.find((f) => f.tipo === 'visita') || fs[0];
      const lugar = [v.ciudad, v.dispositivo, v.navegador, v.origen && v.origen !== 'Misma tienda' && `llegó por ${v.origen}`].filter(Boolean).join(' · ');
      const n = visitasPorPersona.get(fs[0].visitante);
      const acciones = fs.filter((f, i) => !(f.tipo === 'visita' && !idDePagina(f.pagina) && i > 0));
      return `<div class="sesion"><p class="quien">${esc(fLarga.format(fs[0].ts))} · ${esc(lugar)}${n > 1 ? ` · ${n}.ª vez en este periodo` : ''}</p>
        <ol>${acciones.map((f) => `<li>${f.tipo === 'pedido_enviado' ? QUE[f.tipo](f) : esc((QUE[f.tipo] || ((x) => x.tipo))(f))}</li>`).join('')}</ol></div>`;
    }).join('') || '<p class="vacio-lista">Todavía nada en este periodo.</p>';
    $('#mas-sesiones').hidden = lista.length <= sesionesVisibles;
  }

  // ── Controles ─────────────────────────────────────────────────────────────
  $('#rangos').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-r]'); if (!b) return;
    rango = b.dataset.r;
    document.querySelectorAll('#rangos button').forEach((x) => x.setAttribute('aria-pressed', x === b));
    cargar();
  });
  $('#mas-sesiones').addEventListener('click', () => { sesionesVisibles += 30; pintarSesiones(); });
  $('#guardar-clave').addEventListener('click', () => {
    const v = $('#token').value.trim(); if (!v) return;
    localStorage.setItem(CLAVE, v); $('#token').value = ''; cargar();
  });
  $('#ej-nocontar').textContent = new URL('./?nocontar', location.href).href;
  cargar();
})();
