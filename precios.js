// Editor de precios.csv desde el celular (27-nov). Por qué: el dueño no tiene espacio en Google Sheets; precios.csv
// vive en el mismo repositorio de la tienda y este editor lo guarda directo en GitHub (API de contenidos), sin
// computadora. La tienda y las páginas de cada perfume lo leen en vivo (datos.js, ficha.js).
// Desde el 27-nov también AGREGA (de los 24.063 perfumes de buscador_perfumes.json), QUITA (borra la fila; el historial
// de GitHub la guarda) y ARCHIVA (visible = no: deja de verse pero conserva sus precios para restaurarlo). Un perfume
// agregado sale con precio y épocas sugeridos; su foto, notas y página los arma la computadora sola (reconstruir.sh,
// cada 5 minutos) a partir de la fuente.
// La clave de GitHub NUNCA va en el código: el dueño la pega una vez y queda solo en el navegador de su teléfono.
(function () {
  'use strict';
  const C = window.TIENDA_CONFIG || {}, L = window.Logica;
  const REPO = C.repoGithub || '', ARCHIVO = L.urlHoja(C.hojaCatalogo) || 'precios.csv';
  const API = `https://api.github.com/repos/${REPO}/contents/${ARCHIVO}`;
  const CLAVE = 'leparfum_github_token';
  // Firma de los cambios: el repositorio es público, así que nunca el correo personal (mismo criterio que publicar.sh).
  const FIRMA = { name: 'Le Parfum', email: 'tienda@localhost' };
  const DISP = [['con_caja', 'con caja'], ['sin_caja', 'sin caja'], ['ambas', 'con y sin caja'], ['no', 'no disponible']];
  const POR_PAGINA = 40;
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  let doc = null;            // { cab, filas, fin, bom } del archivo tal como está en GitHub
  let items = [];            // un objeto por perfume, con lo original y lo editado
  const cambios = new Map(); // id → item editado
  let mostrar = POR_PAGINA, permiso = false, pestana = 'tienda';
  let indice = null;         // buscador_perfumes.json, se baja solo al abrir «Agregar»
  const EPOCA = { P: 'Primavera', V: 'Verano', O: 'Otoño', I: 'Invierno' };
  const GENERO = { m: 'mujer', h: 'hombre', u: 'unisex' };
  const huella = (o) => JSON.stringify([o.sin, o.con, o.disp, o.temp, o.vis, o.ml]);

  // ── CSV crudo: se conserva cada celda y el orden de columnas; solo se reescriben las filas que cambian ──
  function partirCsv(t) {
    const bom = t.charCodeAt(0) === 0xFEFF; if (bom) t = t.slice(1);
    const fin = t.includes('\r\n') ? '\r\n' : '\n';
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
    const cab = filas.shift() || [];
    return { cab, filas: filas.filter((f) => f.some((x) => x.trim() !== '')), fin, bom };
  }
  const celda = (v) => (/[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v);
  const unirCsv = (d) => (d.bom ? String.fromCharCode(0xFEFF) : '') + [d.cab, ...d.filas].map((f) => f.map((x) => celda(String(x ?? ''))).join(',')).join(d.fin) + d.fin;
  const col = (d, ...nombres) => d.cab.findIndex((h) => nombres.includes(L.norm(h).trim().replace(/\s+/g, '_')));
  function columnas(d) {
    const k = { id: col(d, 'id'), marca: col(d, 'marca'), nombre: col(d, 'nombre'), sin: col(d, 'sin_caja', 'precio_sin_caja'),
      con: col(d, 'con_caja', 'precio_con_caja'), disp: col(d, 'disponible', 'disponibilidad'), temp: col(d, 'temporadas', 'temporada', 'epoca'),
      vis: col(d, 'visible', 'mostrar'), ml: col(d, 'ml', 'mililitros') };
    for (const [c, nombre] of [['sin', 'sin caja'], ['con', 'con caja'], ['disp', 'disponible'], ['temp', 'temporadas'], ['vis', 'visible'], ['ml', 'ml']]) {
      if (k[c] < 0) { d.cab.push(nombre); k[c] = d.cab.length - 1; }
    }
    if (k.id < 0) throw new Error('el archivo no tiene la columna «id»');
    // 29-nov, pedido del dueño: ver de qué precios de tienda salió cada precio y qué porcentaje se aplicó. Solo se
    // LEEN (si faltan no se crean): las escribe datos/calcular_precios.py.
    Object.assign(k, { liv: col(d, 'precio_liverpool'), amz: col(d, 'precio_amazon'), prom: col(d, 'precio_promedio'),
      pcc: col(d, 'porcentaje_con_caja'), psc: col(d, 'porcentaje_sin_caja'), pam: col(d, 'peso_amazon'), fg: col(d, 'factor_gama'), fgs: col(d, 'factor_gama_sin_caja'), anc: col(d, 'ancla_gama'), est: col(d, 'liverpool_estuche'), url: col(d, 'url_liverpool'), vend: col(d, 'vendedor_liverpool'),
      rest: col(d, 'referencia_estimada'), rde: col(d, 'estimado_de'),
      // 29-nov 21:53: precio de otra tienda (lista del dueño) para los que Liverpool no tiene.
      otra: col(d, 'precio_otra_tienda'), otn: col(d, 'otra_tienda') });
    return k;
  }

  // ── Base64 en UTF-8 (la API de GitHub manda y recibe el archivo así; btoa solo no sabe de acentos) ──
  function aBase64(s) {
    const b = new TextEncoder().encode(s); let r = '';
    for (let i = 0; i < b.length; i += 0x8000) r += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
    return btoa(r);
  }
  const deBase64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(String(s).replace(/\s/g, '')), (c) => c.charCodeAt(0)));

  const token = () => localStorage.getItem(CLAVE) || '';
  const cabeceras = () => ({ Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + token(), 'X-GitHub-Api-Version': '2022-11-28' });
  // 1-dic: se lee «en crudo» y la huella (sha) se calcula aquí, igual que la calcula git. Antes se leía en el formato
  // normal de GitHub, que devuelve el contenido VACÍO cuando el archivo pasa de 1 MB: precios.csv pesa 0,77 MB y crece
  // con cada perfume que entra por un pedido. Leer vacío y guardar habría borrado la lista entera.
  async function leerCrudo(url) {
    const r = await fetch(url, { headers: { ...cabeceras(), Accept: 'application/vnd.github.raw+json' }, cache: 'no-store' });
    if (!r.ok) return { r };
    const b = new Uint8Array(await r.arrayBuffer()), cab = new TextEncoder().encode(`blob ${b.length}\0`);
    const todo = new Uint8Array(cab.length + b.length); todo.set(cab); todo.set(b, cab.length);
    const sha = [...new Uint8Array(await crypto.subtle.digest('SHA-1', todo))].map((x) => x.toString(16).padStart(2, '0')).join('');
    const texto = new TextDecoder().decode(b);
    if (!/^\s*"?id"?\s*,/i.test(texto) || texto.split('\n').length < 100)
      throw new Error('la lista llegó vacía o incompleta de GitHub; no se toca nada. Recarga la página en un minuto');
    return { r, texto, sha };
  }
  async function leerDeGithub() {
    const x = await leerCrudo(API + '?ref=' + encodeURIComponent(C.ramaGithub || 'master') + '&t=' + Date.now());
    if (x.r.status === 404) {
      // Puede ser otra rama principal: se prueba sin indicar la rama.
      const x2 = await leerCrudo(API + '?t=' + Date.now());
      if (!x2.r.ok) throw new Error(errorGithub(x2.r.status));
      return { texto: x2.texto, sha: x2.sha, rama: null };
    }
    if (!x.r.ok) throw new Error(errorGithub(x.r.status));
    return { texto: x.texto, sha: x.sha, rama: C.ramaGithub || 'master' };
  }
  function errorGithub(s) {
    return { 401: 'la clave no es válida o caducó: crea una nueva y pégala arriba',
      403: 'la clave no tiene permiso para guardar (al crearla, «Contents» debe estar en «Read and write»)',
      404: 'la clave no tiene acceso al repositorio de la tienda (al crearla, elige el repositorio ' + REPO + ')',
      409: 'otra persona guardó al mismo tiempo', 422: 'el archivo cambió mientras editabas' }[s] || 'GitHub respondió ' + s;
  }

  // ── Cargar: con clave, directo de GitHub (lo más reciente); sin clave, el archivo publicado (solo para ver) ──
  async function cargar() {
    let texto;
    if (token()) {
      try { texto = (await leerDeGithub()).texto; permiso = true; marcarClave(true); }
      catch (e) { permiso = false; marcarClave(false, e.message); }
    } else marcarClave(null);
    if (texto == null) {
      const r = await fetch(ARCHIVO + '?t=' + Date.now(), { cache: 'no-store' });
      if (!r.ok) throw new Error('no se pudo leer ' + ARCHIVO + ' (' + r.status + ')');
      texto = await r.text();
    }
    doc = partirCsv(texto);
    const k = columnas(doc);
    items = doc.filas.map((f) => {
      const o = { id: String(f[k.id]).trim(), marca: f[k.marca] || '', nombre: f[k.nombre] || '',
        sin: String(L.pesos(f[k.sin]) || ''), con: String(L.pesos(f[k.con]) || ''),
        disp: L.leerDisponible(f[k.disp]) || 'no', temp: L.leerTemporadas(f[k.temp]) || [],
        vis: !['no', '0', 'false', 'oculto', 'ocultar'].includes(L.norm(f[k.vis] || '').trim()),
        ml: String(f[k.ml] || '').replace(/[^0-9]/g, '') };
      const celda = (i) => (i >= 0 ? f[i] || '' : '');
      o.ref = { liv: celda(k.liv), amz: celda(k.amz), prom: celda(k.prom), pcc: celda(k.pcc), psc: celda(k.psc), pam: celda(k.pam), fg: celda(k.fg), fgs: celda(k.fgs), anc: celda(k.anc), est: celda(k.est), url: celda(k.url), vend: celda(k.vend), rest: celda(k.rest), rde: celda(k.rde), otra: celda(k.otra), otn: celda(k.otn) };   // fuera de huella: no es editable
      o.orig = huella(o); o.estado = 'normal';   // estado: normal · nuevo (agregado, aún sin guardar) · quitar
      return o;
    }).filter((o) => o.id);
    cambios.clear(); pintarReglas(); pintar();
  }

  function marcarClave(ok, motivo) {
    const e = $('#estado-clave');
    e.className = 'estado-clave' + (ok === true ? ' ok' : ok === false ? ' mal' : '');
    e.textContent = ok === true ? '✓ Clave guardada en este teléfono: puedes guardar cambios.'
      : ok === false ? 'No se puede guardar: ' + motivo + '.' : 'Sin clave: puedes ver los precios, pero para guardar pega tu clave arriba.';
    $('#titulo-clave').textContent = ok === true ? 'Clave para guardar (ya puesta)' : 'Clave para guardar';
    $('#caja-clave').open = ok !== true;
  }

  // ── Lista ──
  const valido = (v) => { const n = L.pesos(v); return n >= 50 && n <= 500000; };
  const mlValido = (v) => v === '' || (/^[0-9]+$/.test(v) && +v >= 1 && +v <= 1000);   // vacío = sin dato
  const enPestana = (o) => (pestana === 'archivo' ? !o.vis && o.estado !== 'quitar' : o.vis || o.estado === 'quitar');
  const coincideTexto = (q, texto) => !q || q.split(/\s+/).every((w) => texto.includes(w));
  function visibles() {
    const q = L.norm($('#buscar').value).trim(), solo = $('#solo-cambios').checked;
    const fF = $('#f-fuente').value, fG = $('#f-gama').value, fR = $('#f-razon').value, fP = $('#f-pct').value, orden = $('#f-orden').value;
    // 30-nov 17:40 (pedido del dueño: «mejora la facilidad al buscar y cambiar perfumes… agrega herramientas útiles,
    // filtros»): marca, disponibilidad, frente al precio de la regla y rango del precio con caja.
    const fM = $('#f-marca').value, fD = $('#f-disp').value, fRg = $('#f-regla').value, desde = parseFloat($('#f-desde').value), hasta = parseFloat($('#f-hasta').value);
    const pasa = (o) => {
      if (fM && o.marca !== fM) return false;
      if (fD && o.disp !== fD) return false;
      const pc = L.pesos(o.con);
      if (isFinite(desde) && !(pc >= desde)) return false;
      if (isFinite(hasta) && !(pc <= hasta)) return false;
      const d = diag(o);
      if (fRg && d.regla !== fRg) return false;
      if (fF && !(BANDERAS.includes(fF) ? d[fF] : d.fuente === fF)) return false;
      if (fG && d.gama !== fG) return false;
      if (fR && !(isFinite(d.razon) && (fR === 'm50' ? d.razon < 50 : fR === '50a90' ? d.razon >= 50 && d.razon < 90 : fR === '90a100' ? d.razon >= 90 && d.razon <= 100 : d.razon > 100))) return false;
      if (fP && !(isFinite(d.pctCon) && (fP === 'm45' ? d.pctCon < 45 : fP === '45a60' ? d.pctCon >= 45 && d.pctCon < 60 : d.pctCon >= 60))) return false;
      return true;
    };
    const clave = { razon: (o) => diag(o).razon, dif: (o) => -diag(o).dif, prom: (o) => -num(o.ref.prom), con: (o) => -L.pesos(o.con), pct: (o) => diag(o).pctCon, barato: (o) => L.pesos(o.con) }[orden];
    const val = (o) => { const v = clave ? clave(o) : 0; return isFinite(v) ? v : Infinity; };   // sin dato, al final
    // Los recién agregados van primero: es lo que el dueño está mirando.
    const az = (o) => o.marca + ' ' + o.nombre;
    return items.filter((o) => enPestana(o) && (!solo || cambios.has(o.id)) && coincideTexto(q, L.norm(o.marca + ' ' + o.nombre + ' ' + o.id)) && pasa(o))
      .sort((a, b) => (b.estado === 'nuevo') - (a.estado === 'nuevo') || (orden === 'az' ? az(a).localeCompare(az(b), 'es') : val(a) - val(b)));
  }
  // Cada opción de los filtros dice cuántos perfumes de la pestaña cumplen esa condición sola.
  function contarFiltros() {
    const enEsta = items.filter(enPestana), base = enEsta.map((o) => ({ ...diag(o), disp: o.disp }));
    // Marcas de la pestaña, de la A a la Z, con cuántos perfumes tiene cada una (se rehace al cambiar de pestaña).
    const sel = $('#f-marca'), actual = sel.value, cuenta = new Map();
    enEsta.forEach((o) => cuenta.set(o.marca, (cuenta.get(o.marca) || 0) + 1));
    const ms = [...cuenta.keys()].sort((a, b) => a.localeCompare(b, 'es'));
    sel.innerHTML = '<option value="">Todas</option>' + ms.map((m) => `<option value="${esc(m)}">${esc(m)} (${cuenta.get(m)})</option>`).join('');
    sel.value = ms.includes(actual) ? actual : '';
    const cumple = {
      'f-disp': (d, v) => d.disp === v,
      'f-regla': (d, v) => d.regla === v,
      'f-fuente': (d, v) => (BANDERAS.includes(v) ? d[v] : d.fuente === v),
      'f-gama': (d, v) => d.gama === v,
      'f-razon': (d, v) => isFinite(d.razon) && (v === 'm50' ? d.razon < 50 : v === '50a90' ? d.razon >= 50 && d.razon < 90 : v === '90a100' ? d.razon >= 90 && d.razon <= 100 : d.razon > 100),
      'f-pct': (d, v) => isFinite(d.pctCon) && (v === 'm45' ? d.pctCon < 45 : v === '45a60' ? d.pctCon >= 45 && d.pctCon < 60 : d.pctCon >= 60),
    };
    Object.entries(cumple).forEach(([id, f]) => $('#' + id).querySelectorAll('option[value]:not([value=""])').forEach((op) => {
      op.dataset.t = op.dataset.t || op.textContent;
      op.textContent = `${op.dataset.t} (${base.filter((d) => f(d, op.value)).length})`;
    }));
  }
  function pintar() {
    const enTienda = items.filter((o) => o.vis && o.estado !== 'quitar').length, archivados = items.filter((o) => !o.vis && o.estado !== 'quitar').length;
    $('#tab-tienda').textContent = `En la tienda (${enTienda})`; $('#tab-archivo').textContent = `Archivados (${archivados})`;
    document.querySelectorAll('.pestanas button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.p === pestana)));
    const agregar = pestana === 'agregar';
    $('#vista-lista').hidden = agregar; $('#vista-agregar').hidden = !agregar;
    if (agregar) pintarAgregar();
    else {
      contarFiltros();
      const lista = visibles();
      const nq = lista.filter((o) => o.estado === 'quitar').length, n = lista.length - nq;
      $('#cuenta').textContent = `${n} perfume${n === 1 ? '' : 's'}` + (nq ? ` · ${nq} más se quitará${nq === 1 ? '' : 'n'} al guardar` : '') + (pestana === 'archivo' ? ' archivados: no se ven en la tienda y guardan sus precios' : '') + (permiso ? '' : ' · solo lectura');
      $('#lista').innerHTML = lista.slice(0, mostrar).map(fila).join('') || `<p class="vacio">${pestana === 'archivo' ? 'No hay perfumes archivados. Para archivar uno, búscalo en «En la tienda» y pulsa «Archivar».' : 'Ningún perfume coincide con la búsqueda.'}</p>`;
      $('#ver-mas').hidden = lista.length <= mostrar;
    }
    botonGuardar();
  }
  // Precios de referencia de las tiendas y qué porcentaje del promedio es el precio puesto (29-nov). En el archivo los
  // porcentajes van con coma decimal («66,7973»); los precios, sin separador de miles.
  const num = (v) => parseFloat(String(v == null ? '' : v).replace(',', '.'));
  const pct = (v) => (Math.round(v * 10) / 10).toLocaleString('es-MX') + ' %';
  // Precio que da la regla: el mismo redondeo que datos/calcular_precios.py (de 50 en 50; si faltan 20 o menos, sube).
  // Se marca en rojo si el precio puesto se aparta MÁS de un escalón (50): comparar porcentajes daba falsas alarmas en
  // los baratos, donde un escalón de 50 sobre 500 pesos mueve 10 puntos (Fantasy, CK IN2U; prueba del 29-nov).
  const redondear = (x) => { const b = Math.floor(x / 50) * 50; return b + 50 - x <= 20 ? b + 50 : b; };
  // Gamas por precio de Liverpool (29-nov 16:40, regla del dueño). Los mismos cortes que datos/calcular_precios.py (GAMAS).
  const GAMAS = [[2000, 'hasta 2.000'], [4000, '2.001 a 4.000'], [Infinity, '4.001 o más']];
  const gama = (liv) => GAMAS.find(([tope]) => liv <= tope)[1];
  // La regla de precios del dueño (29-nov 18:52, mínimo y máximo 30-nov). COPIA de las constantes de
  // datos/calcular_precios.py (CAJA_ALTO/BAJO, SUELTO_ALTO/BAJO, PISO, DESDE_MAX, MIN_*, MAX_*): si cambian allá, cambiarlas
  // aquí. pruebas.js comprueba que las dos cuentas dan lo mismo.
  const REGLA = { desde: 1000, hasta: 7000, caja: { alto: 70, bajo: 45, min: 700, max: 3150 }, sin: { alto: 40, bajo: 25, min: 550, max: 1750 } };
  const precioRegla = (ref, g) => {
    const t = Math.max(0, Math.min(1, (ref - REGLA.desde) / (REGLA.hasta - REGLA.desde)));
    return Math.min(g.max, Math.max(g.min, redondear((ref * (g.alto - (g.alto - g.bajo) * t)) / 100)));
  };
  // Cuadro «Cómo se calculan los precios»: las reglas (los números escritos aquí son los de datos/calcular_precios.py;
  // si cambian allá, cambiarlos aquí) y los datos sacados del archivo que se acaba de leer.
  function pintarReglas() {
    // 29-nov 19:40 (orden del dueño: «es el 100% liverpool… dejalo en la pagina el costo de amazon, pero que el calculo
    // no se base en eso»). Lo de antes (peso de Amazon y % por gama) sigue en datos/calcular_precios.py con SOLO_LIVERPOOL.
    const conLiv = items.filter((o) => num(o.ref.liv) > 0), conAmz = conLiv.filter((o) => num(o.ref.amz) > 0).length;
    const soloAmz = items.filter((o) => diag(o).fuente === 'soloamz').length, deOtra = items.filter((o) => diag(o).fuente === 'otra').length;
    $('#reglas-datos').innerHTML = `
      <p><b>1 · Precio de referencia = 100 % Liverpool</b> (regla del 29-nov 19:40):</p>
      <ul>
        <li>El precio de tu tienda sale solo del precio de Liverpool, en el mismo tamaño.</li>
        <li>El precio de Amazon se muestra en cada perfume como dato, para comparar, pero no entra en la cuenta.</li>
        <li>Si el sistema no encontró el precio de Liverpool: se usa el precio de tu lista (29-nov 21:53), que a veces es de Liverpool y si no de otra tienda, en este orden: Sears, Suburbia, Sanborns, Coppel, Soriana, Sam's, Costco, Bodega Aurrera. Mismo cálculo que con Liverpool.</li>
        <li>Si tampoco está en tu lista: el precio sale del promedio de su marca (Liverpool y tu lista), mezclado con la mediana general, y se marca para revisarlo.</li>
      </ul>
      <p><b>2 · Tu precio, sobre Liverpool</b> (costo 350 con caja y 280 sin caja; regla del 29-nov):</p>
      <ul>
        <li>Con caja: 70 % de Liverpool en 1.000 o menos, bajando parejo hasta 45 % en 7.000 (3.150); de ahí para arriba, 3.150 (desde 29-nov 20:06; antes 75 % → 50 %).</li>
        <li>Sin caja: 40 % de Liverpool en 1.000 o menos, bajando parejo hasta 25 % en 7.000 (1.750); de ahí para arriba, 1.750 (antes 45 % → 25 %).</li>
        <li>Ejemplos: Liverpool 2.000 → 1.300 / 750 · 4.000 → 2.300 / 1.300 · 6.000 → 2.950 / 1.650.</li>
        <li>Nunca menos de 700 con caja ni 550 sin caja (el doble del costo), ni más de 3.150 / 1.750.</li>
        <li>Meta (no regla): en promedio 6 veces el costo con caja (2.100) y 4 veces sin caja (1.120).</li>
      </ul>
      <p><b>3 · Redondeo:</b> de 50 en 50; si faltan 20 pesos o menos para el siguiente, sube (1.680 → 1.700; 1.670 → 1.650).</p>
      <p><b>4 · De dónde salen los datos</b> (${items.length} perfumes, en la tienda y archivados):</p>
      <ul>
        <li>${conLiv.length} con precio de Liverpool (${conAmz} de ellos también con Amazon, solo como dato).</li>
        <li>${deOtra} con precio de tu lista (Liverpool, Sears, Coppel, Sanborns…): se ven en ámbar; el sistema no comprobó ese precio.</li>
        <li>${soloAmz} solo con Amazon y sin precio en tu lista: precio estimado por su marca. Se marcan en rojo para revisarlos.</li>
        <li>${items.filter((o) => o.ref.est === 'si').length} donde Liverpool solo vende el estuche de regalo (frasco con extras):
          se usa el precio del estuche, porque en Liverpool cuesta lo mismo que el frasco solo (CH Men: 2.850 los dos).</li>
        <li>${items.filter((o) => o.ref.vend === 'otro').length} con precio de otro vendedor dentro de la página de Liverpool (no de Liverpool): se marcan para revisarlos.</li>
        <li>${items.filter((o) => diag(o).fuente === 'estimado').length} sin ninguna tienda: su precio sale del promedio de Liverpool de su marca (mezclado con la mediana general) y se ven en ámbar.</li>
        <li>${items.filter((o) => diag(o).fuente === 'sinref').length} sin referencia ni estimación: precio anterior o puesto a mano.</li>
      </ul>
      <p class="nota">Mercado Libre, Palacio de Hierro, Walmart, Sam's y las tiendas oficiales bloquean a los programas que leen precios: no se usan.</p>`;
  }
  // Diagnóstico de cada perfume para las marcas y los filtros (29-nov 16:50, pedido del dueño: «mas filtros para
  // identificar errores, diferencias de precios, porcentajes, si liverpool o amazon lo tienen»).
  //   fuente (desde 29-nov 19:40): liverpool (100 % Liverpool) · soloamz (sin Liverpool; estimado por marca) · antes: dos / gama / descartado (Amazon < 50 %,
  //   también usa la gama) · soloamz (ninguna tienda departamental) · sinref (sin referencia: precio viejo o a mano)
  // 29-nov 18:15: «estimado» = ninguna tienda lo tiene y el precio sale del promedio de su marca (columna «referencia
  // estimada»); «arriba» = el mínimo de 700 (el doble del costo) queda por encima del precio de la tienda: casi siempre
  // es otro tamaño u otro producto; «sinmarca» = estimado sin ningún perfume de su marca con tienda (mediana general).
  const BANDERAS = ['estuche', 'otro', 'amzcara', 'lejos', 'revisar', 'arriba', 'sinmarca'];
  function diag(o) {
    const r = o.ref || {}, p = num(r.prom), liv = num(r.liv), amz = num(r.amz), w = num(r.pam);
    // 29-nov 19:40: 100 % Liverpool. «liverpool» = tiene Liverpool (Amazon, si está, solo es dato) · «soloamz» = Liverpool no
    // lo tiene y Amazon sí: precio estimado por su marca.
    // 29-nov 21:53: «otra» = Liverpool no lo tiene y el precio sale de otra tienda (Sears, Suburbia, Sanborns, Coppel…) de la
    // lista que trajo el dueño; sin esto esos perfumes salían como «soloamz» (alerta roja equivocada).
    const fuente = !(p > 0) ? (num(r.rest) > 0 ? (amz > 0 ? 'soloamz' : 'estimado') : 'sinref') : liv > 0 ? 'liverpool' : num(r.otra) > 0 ? 'otra' : 'soloamz';
    const lado = (actual, regla) => { const a = L.pesos(actual), rg = num(regla); return a > 0 && rg > 0 && p > 0 ? Math.abs(a - redondear((p * rg) / 100)) : NaN; };
    const dc = lado(o.con, r.pcc), ds = lado(o.sin, r.psc), dif = Math.max(isFinite(dc) ? dc : 0, isFinite(ds) ? ds : 0);
    const lejos = dif > 50, estuche = r.est === 'si', otro = r.vend === 'otro', amzcara = liv > 0 && amz > liv;
    // Precio que da la regla VIGENTE (30-nov), calculado aquí con la misma cuenta que datos/calcular_precios.py
    // (un_precio), sobre la referencia de la fila: la de la tienda o, si ninguna lo tiene, la estimada. No se usa el %
    // escrito en la fila porque en los exhibidos (que el recálculo no toca) ese % puede ser de una regla anterior.
    const base = p > 0 ? p : num(r.rest);
    const rCon = base > 0 ? precioRegla(base, REGLA.caja) : NaN, rSin = base > 0 ? precioRegla(base, REGLA.sin) : NaN;
    const regla = isFinite(rCon) && isFinite(rSin) ? (L.pesos(o.con) === rCon && L.pesos(o.sin) === rSin ? 'igual' : 'distinto') : 'sinregla';
    const arriba = p > 0 && L.pesos(o.con) > p, sinmarca = fuente === 'estimado' && /^ninguno/.test(r.rde || '');
    return { rCon, rSin, regla, fuente, otn: r.otn || '', estuche, otro, amzcara, lejos, dif, arriba, sinmarca, gama: liv > 0 ? gama(liv) : '', razon: liv > 0 && amz > 0 ? (amz / liv) * 100 : NaN,
      pctCon: p > 0 && L.pesos(o.con) > 0 ? (L.pesos(o.con) / p) * 100 : NaN,
      revisar: lejos || estuche || otro || arriba || fuente === 'soloamz' || fuente === 'sinref' || fuente === 'estimado' };
  }
  function marcas(d) {
    const m = [];
    if (d.fuente === 'soloamz') m.push(['alerta', 'Liverpool no lo tiene: precio estimado por su marca (Amazon solo es dato)']);
    if (d.fuente === 'otra') m.push(['aviso', `Precio de ${esc(d.otn || 'otra tienda')}, de tu lista: el sistema no lo encontró y no lo comprobó`]);
    if (d.fuente === 'sinref') m.push(['alerta', 'Sin precio de referencia']);
    if (d.sinmarca) m.push(['alerta', 'Estimado sin ningún perfume de su marca en tiendas: revisar a mano']);
    else if (d.fuente === 'estimado') m.push(['aviso', 'Precio estimado: ninguna tienda lo tiene, sale del promedio de su marca']);
    if (d.arriba) m.push(['alerta', 'El mínimo de 700 queda arriba del precio de la tienda: revisar si es el mismo producto']);
    if (d.lejos) m.push(['alerta', 'No sigue la regla']);
    if (d.estuche) m.push(['aviso', 'Liverpool solo lo vende en estuche de regalo']);
    if (d.otro) m.push(['aviso', 'Precio de otro vendedor dentro de Liverpool, no de Liverpool']);
    if (d.amzcara) m.push(['', 'Amazon más caro que Liverpool (solo dato)']);
    if (d.fuente === 'liverpool') m.push(['ok', '100 % Liverpool']);
    return m.length ? `<p class="marcas">${m.map(([c, t]) => `<span class="marca ${c}">${t}</span>`).join('')}</p>` : '';
  }
  function refHtml(o) {
    const r = o.ref || {}, p = num(r.prom), dinero = (v) => esc(L.dinero(v, C));
    if (!(p > 0) && num(r.rest) > 0) {
      return marcas(diag(o)) + `<div class="ref sin-ref"><p>${num(r.amz) > 0 ? 'Liverpool no lo tiene.' : 'Ninguna tienda lo tiene.'} <b>Referencia estimada ${dinero(num(r.rest))}</b>:
        promedio de ${esc(/^ninguno/.test(r.rde || '') ? 'todos los perfumes (no hay ninguno de su marca)' : `${r.rde}`)}, mezclado con la mediana general; encima, la regla de porcentajes (punto 2).${num(r.amz) > 0 ? ` Amazon lo tiene a ${dinero(num(r.amz))}: solo dato, no entra en la cuenta.` : ''}</p>
        <p>Con caja ${L.pesos(o.con) > 0 ? dinero(L.pesos(o.con)) : '—'} · Sin caja ${L.pesos(o.sin) > 0 ? dinero(L.pesos(o.sin)) : '—'}</p></div>`;
    }
    if (!(p > 0)) return marcas(diag(o)) + '<div class="ref sin-ref">Sin precio de referencia de tiendas: este precio es el anterior o puesto a mano.</div>';
    const liv = num(r.liv), amz = num(r.amz);
    // 29-nov 19:40: 100 % Liverpool; Amazon se muestra con su razón frente a Liverpool, solo como dato.
    const razon = liv > 0 && amz > 0 ? pct((amz / liv) * 100) : '';
    const como = liv > 0 ? `100 % Liverpool${amz > 0 ? `; Amazon cuesta el ${razon} de Liverpool: solo dato, no entra en la cuenta` : ''}`
      : num(r.otra) > 0 ? `precio de ${esc(r.otn || 'otra tienda')}, de tu lista (el sistema no lo encontró)${amz > 0 ? '; Amazon solo es dato' : ''}` : 'solo Amazon: Liverpool no lo tiene';
    const lado = (nombre, actual, regla) => {
      const a = L.pesos(actual), real = a > 0 ? (a / p) * 100 : NaN, rg = num(regla), deRegla = rg > 0 ? redondear((p * rg) / 100) : NaN;
      const lejos = isFinite(real) && isFinite(deRegla) && Math.abs(a - deRegla) > 50;
      return `<span class="${lejos ? 'lejos' : ''}">${nombre}: ${a > 0 ? dinero(a) : '—'} = ${isFinite(real) ? pct(real) : '—'} de ${liv > 0 ? 'Liverpool' : 'la referencia'}${
        isFinite(deRegla) ? ` · la regla da ${pct(rg)} → ${dinero(deRegla)}${lejos ? ' (no sigue la regla)' : ''}` : ''}</span>`;
    };
    const enlace = liv > 0 && /^https:\/\/www\.liverpool\.com\.mx\//.test(r.url || '')
      ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">Liverpool ${dinero(liv)}${r.est === 'si' ? ' (estuche)' : ''}</a>` : `Liverpool ${liv > 0 ? dinero(liv) : 'no lo tiene'}`;
    return `${marcas(diag(o))}<div class="ref"><p>${enlace} · Amazon ${amz > 0 ? dinero(amz) : 'no lo tiene'}${o.ml ? ` · ${esc(o.ml)} ml` : ''}</p>
      <p><b>Referencia ${dinero(p)}</b> (${como})</p><p>${lado('Con caja', o.con, r.pcc)}<br>${lado('Sin caja', o.sin, r.psc)}</p></div>`;
  }
  // 2-dic: los archivados casi nunca tienen foto guardada (4.475 de 4.912): pedir primero la guardada era una petición
  // fallida por foto antes de la buena. Los de la tienda (todos con foto guardada) siguen igual; si falla, la otra.
  const foto = (o) => {
    const g = `img/${encodeURIComponent(o.id)}.webp`, f = `https://fimgs.net/mdimg/perfume/375x500.${encodeURIComponent(o.id)}.jpg`;
    return `<img class="foto" src="${o.vis ? g : f}" data-f="${o.vis ? f : g}" loading="lazy" alt="">`;
  };
  function fila(o) {
    const dis = permiso ? '' : ' disabled';
    if (o.estado === 'quitar') {
      return `<article class="item quitado cambiado" data-id="${esc(o.id)}"><h2>${esc(o.nombre)}<small>${esc(o.marca)}</small></h2>
        <p class="nota-item">Se quitará de la tienda al guardar.</p>
        <div class="acciones"><button type="button" class="btn btn-borde" data-a="no-quitar">No quitar</button></div></article>`;
    }
    return `<article class="item${cambios.has(o.id) ? ' cambiado' : ''}${o.vis ? '' : ' oculto-tienda'}" data-id="${esc(o.id)}">
      <div class="cabeza">${foto(o)}<h2>${esc(o.nombre)}<small>${esc(o.marca)}</small></h2></div>
      ${refHtml(o)}
      ${o.estado === 'nuevo' ? '<p class="nota-item">Nuevo: revisa el precio y las épocas sugeridas. Al guardar, la foto, las notas y su página se agregan solas (unos 10 minutos).</p>' : ''}
      <div class="campos">
        <label>Sin caja ($)<input data-c="sin" inputmode="numeric" value="${esc(o.sin)}" class="${valido(o.sin) ? '' : 'mal'}"${dis}></label>
        <label>Con caja ($)<input data-c="con" inputmode="numeric" value="${esc(o.con)}" class="${valido(o.con) ? '' : 'mal'}"${dis}></label>
        <label>Mililitros (ml)<input data-c="ml" inputmode="numeric" value="${esc(o.ml)}" class="${mlValido(o.ml) ? '' : 'mal'}"${dis}></label>
        <label>Disponible<select data-c="disp"${dis}>${DISP.map(([v, t]) => `<option value="${v}"${o.disp === v ? ' selected' : ''}>${t}</option>`).join('')}</select></label>
        <div class="ancho2"><span class="oculto">Épocas del año</span><div class="epocas" role="group" aria-label="Épocas del año">${L.TEMPORADAS.map((t) =>
          `<button type="button" data-t="${t}" aria-pressed="${o.temp.includes(t)}"${dis}>${L.EMOJI_TEMPORADA[t]} ${t}</button>`).join('')}</div></div>
      </div>
      ${reglaRapida(o, dis)}
      <div class="acciones">${o.estado === 'nuevo'
        ? `<button type="button" class="btn btn-borde" data-a="no-agregar"${dis}>No agregar</button>`
        : `<button type="button" class="btn btn-borde" data-a="${o.vis ? 'archivar' : 'restaurar'}"${dis}>${o.vis ? 'Archivar' : 'Restaurar a la tienda'}</button>
           <button type="button" class="btn btn-borde peligro" data-a="quitar"${dis}>Quitar</button>`}</div>
    </article>`;
  }
  // Herramienta rápida (30-nov): enseña el precio de la regla y, si el puesto es otro, un botón que lo copia a las dos
  // casillas. No guarda nada solo: el cambio queda marcado y se aplica al pulsar Guardar, como cualquier otro.
  function reglaRapida(o, dis) {
    if (o.estado === 'quitar') return '';
    const d = diag(o);
    if (d.regla === 'sinregla') return '';
    const txt = `Precio de la regla: <b>${esc(L.dinero(d.rCon, C))}</b> con caja · <b>${esc(L.dinero(d.rSin, C))}</b> sin caja`;
    return `<p class="regla-rapida">${d.regla === 'igual' ? txt + ' · ya lo tiene' : `${txt} <button type="button" class="btn btn-borde" data-a="regla"${dis}>Poner el precio de la regla</button>`}</p>`;
  }
  function anotar(o, art) {
    if (o.estado !== 'normal' || huella(o) !== o.orig) cambios.set(o.id, o); else cambios.delete(o.id);
    if (art) { art.classList.toggle('cambiado', cambios.has(o.id)); art.classList.toggle('oculto-tienda', !o.vis); }
    botonGuardar();
  }
  function botonGuardar() {
    const b = $('#guardar'), n = cambios.size, malos = [...cambios.values()].filter((o) => o.estado !== 'quitar' && (!valido(o.sin) || !valido(o.con) || !mlValido(o.ml || ''))).length;
    b.disabled = !n || !permiso || malos > 0;
    b.textContent = !n ? 'No hay cambios' : malos ? `Revisa ${malos} precio${malos > 1 ? 's' : ''} en rojo` : `Guardar ${n} cambio${n > 1 ? 's' : ''}`;
  }
  // ── Agregar: buscar entre los 24.063 perfumes de la fuente ──
  async function cargarIndice() {
    if (indice) return indice;
    $('#cuenta-agregar').textContent = 'Cargando la lista de perfumes…';
    const r = await fetch('buscador_perfumes.json', { cache: 'no-cache' });
    if (!r.ok) throw new Error('no se pudo leer la lista de perfumes (' + r.status + ')');
    indice = (await r.json()).map((x) => ({ id: String(x[0]), marca: x[1], nombre: x[2], genero: x[3], anio: x[4], sin: x[5], con: x[6], ep: x[7],
      texto: L.norm(x[1] + ' ' + x[2]) }));
    return indice;
  }
  let parecidos = null;   // «¿Quisiste decir…?» (1-dic): se prepara la primera vez que hace falta (~0,1 s)
  const buscarParecidos = (q) => (parecidos = parecidos || L.indiceParecidos(indice, (x) => x.texto))(q);
  // 1-dic: si la lista no tiene NADA parecido, se busca en internet solo, a los 2 s de dejar de escribir. Una vez por
  // texto y como mucho una cada 20 s, porque Amazon frena («vas muy rápido») si se le pide mucho seguido.
  let autoTimer = 0, autoUltimo = 0; const autoHechos = new Set();
  function internetSolo(texto) {
    clearTimeout(autoTimer);
    const q = L.norm(texto).trim();
    if (!permiso || !window.BuscarInternet || q.length < 4 || autoHechos.has(q)) return;
    autoTimer = setTimeout(() => {
      if (L.norm($('#buscar-nuevo').value).trim() !== q || Date.now() - autoUltimo < 20000) return;
      autoHechos.add(q); autoUltimo = Date.now(); buscarEnInternet(texto);
    }, 2000);
  }
  function pintarAgregar() {
    if (!indice) { cargarIndice().then(pintarAgregar).catch((e) => aviso(e.message, 'mal')); return; }
    const q = L.norm($('#buscar-nuevo').value).trim();
    if (q.length < 2) { $('#cuenta-agregar').textContent = `Escribe la marca o el nombre: hay ${indice.length.toLocaleString('es-MX')} perfumes para elegir, de los más conocidos a los menos.`; $('#resultados').innerHTML = ''; return; }
    const porId = new Map(items.map((o) => [o.id, o]));
    const hall = indice.filter((x) => coincideTexto(q, x.texto + ' ' + x.id));
    // 1-dic: con pocos resultados, también los que se escriben casi igual (una letra cambiada: «creed aventis» → Aventus).
    const exactos = new Set(hall.map((x) => x.id));
    if (hall.length < 5 && q.length >= 4) hall.push(...buscarParecidos(q).filter((x) => !exactos.has(x.id)).slice(0, 12));
    const lista = hall.slice(0, 30);
    $('#cuenta-agregar').textContent = hall.length ? `${hall.length} encontrado${hall.length === 1 ? '' : 's'}` + (hall.length > 30 ? ' · se ven los 30 más conocidos; escribe más para afinar' : '') : 'Ninguno coincide. Prueba solo con la marca o con una palabra del nombre.';
    const botonInternet = window.BuscarInternet ? `<div class="libre-inet">${hall.length ? '¿No es ninguno?' : '¿No está?'} <button type="button" class="btn btn-tinta inet-boton" data-internet="1"${permiso ? '' : ' disabled'}>🌐 Buscar «${esc($('#buscar-nuevo').value.trim())}» en internet: ficha, precios y dónde lo venden</button></div>` : '';
    $('#resultados').innerHTML = botonInternet + lista.map((x) => {
      const ya = porId.get(x.id);
      const estado = !ya ? `<button type="button" class="btn btn-tinta" data-agregar="${x.id}"${permiso ? '' : ' disabled'}>Agregar</button>`
        : ya.estado === 'quitar' ? '<span class="ya">Marcado para quitar</span>'
        : ya.vis ? `<span class="ya">${ya.estado === 'nuevo' ? 'Agregado (falta guardar)' : 'Ya está en la tienda'}</span>`
        : `<button type="button" class="btn btn-borde" data-restaurar="${x.id}"${permiso ? '' : ' disabled'}>Está archivado: restaurar</button>`;
      return `<article class="item resultado"><h2>${esc(x.nombre)}<small>${exactos.has(x.id) ? '' : '¿quisiste decir este? · '}${esc(x.marca)} · ${GENERO[x.genero] || 'unisex'}${x.anio ? ' · ' + x.anio : ''}</small></h2>
        <p class="nota-item">${ya && ya.estado !== 'quitar' && L.pesos(ya.con) > 0 ? `En tu lista: ${esc(L.dinero(L.pesos(ya.sin), C))} sin caja · ${esc(L.dinero(L.pesos(ya.con), C))} con caja` : `Precio de la regla: ${esc(L.dinero(x.sin, C))} sin caja · ${esc(L.dinero(x.con, C))} con caja`} · ${[...x.ep].map((e) => EPOCA[e]).filter(Boolean).join(', ') || 'sin época'}</p>${estado}</article>`;
    }).join('');
    if (!hall.length) internetSolo($('#buscar-nuevo').value.trim());
  }
  function agregar(id) {
    const x = indice.find((y) => y.id === id); if (!x || items.some((o) => o.id === id)) return;
    const o = { id, marca: x.marca, nombre: x.nombre, sin: String(x.sin), con: String(x.con), disp: 'no',
      temp: [...x.ep].map((e) => EPOCA[e]).filter(Boolean), vis: true, estado: 'nuevo', orig: '', ml: '100' };   // 100 ml: el tamaño estándar (29-nov)
    if (!o.temp.length) o.temp = L.TEMPORADAS.slice();
    items.push(o); anotar(o);
    aviso(`«${x.nombre}» agregado. Revísalo en «En la tienda» y pulsa Guardar.`, 'ok');
    pintarAgregar();
  }
  $('#resultados').addEventListener('click', (e) => {
    const a = e.target.closest('[data-agregar]'), r = e.target.closest('[data-restaurar]');
    if (e.target.closest('[data-internet]')) { buscarEnInternet($('#buscar-nuevo').value.trim()); return; }
    if (a) agregar(a.dataset.agregar);
    if (r) { const o = items.find((x) => x.id === r.dataset.restaurar); if (o) { o.vis = true; anotar(o); aviso(`«${o.nombre}» vuelve a la tienda al guardar.`, 'ok'); pintarAgregar(); } }
  });
  $('#buscar-nuevo').addEventListener('input', () => pintarAgregar());

  // ── Buscar en internet (1-dic): para agregar perfumes que la lista de 24.063 no tiene (la lista termina en 2024).
  // La computadora trae la ficha de Fragrantica (foto, notas, año) y los precios de Liverpool y Amazon. Un perfume
  // nuevo se agrega con el id de Fragrantica (así la foto se baja sola, como los demás) y su ficha se guarda en
  // datos/extra_internet.json al pulsar Guardar, para que la computadora arme su página igual que la de los demás.
  let inet = null;   // { texto, r }
  function cajaInternet() {
    let d = document.getElementById('p-internet');
    if (!d) { d = document.createElement('div'); d.id = 'p-internet'; $('#resultados').insertAdjacentElement('beforebegin', d); }
    return d;
  }
  async function buscarEnInternet(texto) {
    if (!texto || !window.BuscarInternet) return;
    if (!permiso) { aviso('Para buscar en internet hace falta la clave (arriba).', 'mal'); return; }
    const d = cajaInternet(); inet = null;
    d.innerHTML = '<p class="notas">Anotando la búsqueda…</p>';
    try {
      const r = await window.BuscarInternet.pedir(texto, (m) => { if (!inet) d.innerHTML = `<p class="notas">${esc(m)}</p>`; });
      inet = { texto, r }; pintarInternet();
    } catch (e) { d.innerHTML = `<p class="notas">No se pudo buscar en internet: ${esc(e.message)}</p>`; }
  }
  // Se repinta también tras agregar, para que el botón pase a «Agregado (falta guardar)».
  function pintarInternet() {
    if (!inet) return;
    const { texto, r } = inet;
    cajaInternet().innerHTML = window.BuscarInternet.html(r, texto, {
      botonesFicha: (f) => {
        const ya = items.find((o) => o.id === String(f.fid) && o.estado !== 'quitar');
        return ya ? `<span class="ya">${ya.estado === 'nuevo' ? 'Agregado (falta guardar)' : 'Ya está en la tienda'}</span>`
          : `<button type="button" class="btn btn-tinta" data-ificha="${f.fid}">Agregar a la tienda${!f.ya_en_base && (f.sugerido || r.sugerido) ? ` (${esc(L.dinero((f.sugerido || r.sugerido).con, C))} con caja)` : ''}</button>`;
      },
      botonSugerido: () => (r.fichas || []).some((f) => !f.ya_en_base) ? '' : '<small>Sin ficha de Fragrantica no se puede agregar a la tienda (no hay foto ni notas). Para un cliente, agrégalo en Pedidos; o prueba escribiendo la marca y el nombre completo.</small>',
    }) + '<button type="button" class="btn btn-borde" data-icerrar="1">Cerrar la búsqueda de internet</button>';
  }
  document.addEventListener('click', (e) => {
    if (!e.target.closest('#p-internet')) return;
    if (e.target.closest('[data-icerrar]')) { cajaInternet().innerHTML = ''; inet = null; return; }
    const b = e.target.closest('[data-ificha]'); if (!b || !inet) return;
    const f = (inet.r.fichas || []).find((x) => String(x.fid) === b.dataset.ificha); if (!f) return;
    const id = String(f.fid);
    if (items.some((o) => o.id === id && o.estado !== 'quitar')) return;
    if (f.ya_en_base) { cargarIndice().then(() => { agregar(id); pintarInternet(); }); return; }
    // El precio de ESA ficha (1-dic: una ficha reconocida en un producto de tienda trae el suyo); las búsquedas viejas
    // solo traen el general.
    const s = f.sugerido || inet.r.sugerido;
    // Lo que va a extra_internet.json: el mismo formato que extra.json. Lo ya traducido para mostrar (familia, notas en
    // español, épocas, descripción; 1-dic) no se guarda: el catálogo lo vuelve a hacer con la misma cuenta (presentar.py).
    const { foto, ya_en_base, exacto, familia, concentracion, notas_salida, notas_corazon, notas_fondo, acordes_es,
      temporadas, descripcion, sugerido, de_oferta, ...ficha } = f;
    const o = { id, marca: f.marca, nombre: f.nombre, sin: s ? String(s.sin) : '', con: s ? String(s.con) : '', disp: 'no',
      temp: (temporadas || []).length ? temporadas.slice() : L.TEMPORADAS.slice(), vis: true, estado: 'nuevo', orig: '', ml: '100', _ficha: ficha };
    items.push(o); anotar(o);
    aviso(`«${f.nombre}» agregado${s ? ` con el precio sugerido (${L.dinero(s.con, C)} con caja, ${L.dinero(s.sin, C)} sin caja)` : ' sin precio: ponle uno'}. Revísalo en «En la tienda» y pulsa Guardar.`, 'ok');
    pintarInternet();
  });

  // Guarda en datos/extra_internet.json (repositorio de la tienda) las fichas de los perfumes nuevos traídos de
  // internet. Va ANTES de precios.csv: así la computadora nunca ve en la lista un perfume sin su ficha.
  async function guardarFichasInternet(nuevos, intento = 1) {
    const url = `https://api.github.com/repos/${REPO}/contents/datos/extra_internet.json`, rama = C.ramaGithub || 'master';
    const r = await fetch(url + '?ref=' + encodeURIComponent(rama) + '&t=' + Date.now(), { headers: cabeceras(), cache: 'no-store' });
    if (!r.ok && r.status !== 404) throw new Error(errorGithub(r.status));
    const j = r.ok ? await r.json() : null;
    const lista = j ? JSON.parse(deBase64(j.content)) : [];
    const hay = new Set(lista.map((x) => x.fid));
    const nuevas = nuevos.filter((f) => !hay.has(f.fid)); if (!nuevas.length) return;
    const cuerpo = { message: `Fichas de internet: ${nuevas.map((f) => f.nombre).join(', ').slice(0, 80)}`, branch: rama,
      content: aBase64(JSON.stringify([...lista, ...nuevas], null, 1) + '\n'), committer: FIRMA, author: FIRMA };
    if (j) cuerpo.sha = j.sha;
    const w = await fetch(url, { method: 'PUT', headers: { ...cabeceras(), 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) });
    if ((w.status === 409 || w.status === 422) && intento < 3) return guardarFichasInternet(nuevos, intento + 1);
    if (!w.ok) throw new Error('no se guardó la ficha del perfume nuevo: ' + errorGithub(w.status));
  }
  document.querySelector('.pestanas').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-p]'); if (!b) return;
    pestana = b.dataset.p; mostrar = POR_PAGINA; aviso(''); pintar();
  });

  function aviso(texto, tipo) { const m = $('#mensaje'); m.hidden = !texto; m.className = 'mensaje ' + (tipo || 'info'); m.textContent = texto || ''; if (texto) m.scrollIntoView({ block: 'nearest' }); }

  $('#lista').addEventListener('input', (e) => {
    const art = e.target.closest('.item'), o = art && items.find((x) => x.id === art.dataset.id); if (!o) return;
    const c = e.target.dataset.c;
    if (c === 'sin' || c === 'con') { o[c] = e.target.value.trim(); e.target.classList.toggle('mal', !valido(o[c])); }
    if (c === 'disp') o.disp = e.target.value;
    if (c === 'ml') { o.ml = e.target.value.replace(/[^0-9]/g, ''); e.target.classList.toggle('mal', !mlValido(o.ml)); }
    if (c === 'sin' || c === 'con') { const ref = art.querySelector('.ref'); if (ref) ref.outerHTML = refHtml(o); const rr = art.querySelector('.regla-rapida'); if (rr) rr.outerHTML = reglaRapida(o, ''); }   // el % se recalcula al teclear
    anotar(o, art);
  });
  // Perfume sin foto guardada en la tienda (4.467 de 5.100 el 1-dic: solo se bajan las de los exhibidos): se pide la
  // de la fuente (fimgs.net, la de Fragrantica; tiene foto de los 24.080 de la base). Si tampoco está, se quita el hueco.
  $('#lista').addEventListener('error', (e) => {
    const im = e.target;
    if (!im.classList || !im.classList.contains('foto')) return;
    if (im.dataset.f && !im.dataset.probada) { im.dataset.probada = '1'; im.src = im.dataset.f; } else im.remove();
  }, true);
  $('#lista').addEventListener('click', (e) => {
    const ac = e.target.closest('button[data-a]');
    if (ac) {
      const o = items.find((x) => x.id === ac.closest('.item').dataset.id); if (!o) return;
      const a = ac.dataset.a;
      if (a === 'regla') {
        const d = diag(o); if (d.regla === 'sinregla') return;
        o.con = String(d.rCon); o.sin = String(d.rSin); anotar(o);
        ac.closest('.item').outerHTML = fila(o);
        aviso(`«${o.nombre}»: puesto el precio de la regla (${L.dinero(d.rCon, C)} con caja, ${L.dinero(d.rSin, C)} sin caja). Se aplica al pulsar Guardar.`, 'ok');
        return;
      }
      if (a === 'archivar') { o.vis = false; aviso(`«${o.nombre}» se archivará al guardar: deja de verse en la tienda y queda en «Archivados» con sus precios.`, 'info'); }
      if (a === 'restaurar') { o.vis = true; aviso(`«${o.nombre}» vuelve a la tienda al guardar.`, 'info'); }
      if (a === 'quitar') {
        if (!confirm(`¿Quitar «${o.nombre}» de la tienda?\n\nSe borra de la lista (sus precios también). Si solo quieres esconderlo un tiempo, usa «Archivar». Siempre se puede volver a agregar desde «Agregar».`)) return;
        o.estado = 'quitar';
      }
      if (a === 'no-quitar') o.estado = 'normal';
      if (a === 'no-agregar') { items = items.filter((x) => x !== o); cambios.delete(o.id); botonGuardar(); }
      else anotar(o);
      pintar(); return;
    }
    const b = e.target.closest('button[data-t]'); if (!b) return;
    const art = b.closest('.item'), o = items.find((x) => x.id === art.dataset.id), t = b.dataset.t;
    const tiene = o.temp.includes(t);
    if (tiene && o.temp.length === 1) { aviso('Cada perfume necesita al menos una época del año.', 'info'); return; }
    o.temp = L.TEMPORADAS.filter((x) => (x === t ? !tiene : o.temp.includes(x)));
    b.setAttribute('aria-pressed', String(!tiene));
    anotar(o, art);
  });
  $('#buscar').addEventListener('input', () => { mostrar = POR_PAGINA; pintar(); });
  $('#solo-cambios').addEventListener('change', () => { mostrar = POR_PAGINA; pintar(); });
  document.querySelectorAll('.filtros-editor select').forEach((s) => s.addEventListener('change', () => { mostrar = POR_PAGINA; pintar(); }));
  $('#ver-mas').addEventListener('click', () => { mostrar += POR_PAGINA; pintar(); });
  ['#f-desde', '#f-hasta'].forEach((s) => $(s).addEventListener('input', () => { mostrar = POR_PAGINA; pintar(); }));
  $('#limpiar-filtros').addEventListener('click', () => {
    $('#buscar').value = ''; $('#solo-cambios').checked = false; $('#f-desde').value = ''; $('#f-hasta').value = '';
    document.querySelectorAll('.filtros-editor select').forEach((s) => { s.value = ''; });
    mostrar = POR_PAGINA; pintar();
  });

  // ── Guardar: se baja la versión más reciente, se le aplican SOLO las filas cambiadas y se sube ──
  // Así no se pisa lo que se haya publicado desde la computadora mientras tanto.
  async function guardar(intento = 1) {
    const n = cambios.size; if (!n) return;
    $('#guardar').disabled = true; $('#guardar').textContent = 'Guardando…';
    try {
      const fichas = [...cambios.values()].filter((o) => o._ficha && o.estado === 'nuevo').map((o) => o._ficha);
      if (fichas.length && intento === 1) await guardarFichasInternet(fichas);
      const { texto, sha, rama } = await leerDeGithub();
      const d = partirCsv(texto), k = columnas(d);
      const porId = new Map(d.filas.map((f) => [String(f[k.id]).trim(), f]));
      let aplicados = 0, agregados = 0, quitados = 0, archivados = 0;
      for (const o of cambios.values()) {
        let f = porId.get(o.id);
        if (o.estado === 'quitar') {
          if (f) { d.filas = d.filas.filter((x) => x !== f); quitados++; }
          continue;
        }
        if (!f) {
          if (o.estado !== 'nuevo') continue;   // lo quitaron desde otro lado mientras tanto: no se resucita
          f = d.cab.map(() => ''); f[k.id] = o.id;
          if (k.marca >= 0) f[k.marca] = o.marca;
          if (k.nombre >= 0) f[k.nombre] = o.nombre;
          d.filas.push(f); porId.set(o.id, f); agregados++;
        } else aplicados++;
        if (o.estado === 'normal' && !o.vis && JSON.parse(o.orig)[4]) archivados++;
        while (f.length < d.cab.length) f.push('');
        f[k.sin] = String(L.pesos(o.sin)); f[k.con] = String(L.pesos(o.con));
        // La disponibilidad se escribe con las mismas palabras que se leen; si no se tocó, queda el texto original.
        if (L.leerDisponible(f[k.disp]) !== o.disp) f[k.disp] = DISP.find(([v]) => v === o.disp)[1];
        f[k.temp] = o.temp.join(' / ');
        f[k.vis] = o.vis ? 'si' : 'no';
        f[k.ml] = o.ml || '';
      }
      const partes = [aplicados && `${aplicados} cambio${aplicados === 1 ? '' : 's'}`, agregados && `${agregados} agregado${agregados === 1 ? '' : 's'}`,
        quitados && `${quitados} quitado${quitados === 1 ? '' : 's'}`].filter(Boolean);
      const total = aplicados + agregados + quitados;
      const cuerpo = { message: `Precios: ${partes.join(', ') || 'sin cambios'} desde el celular` + (archivados ? ` (${archivados} archivado${archivados === 1 ? '' : 's'})` : ''), content: aBase64(unirCsv(d)), sha,
        committer: FIRMA, author: FIRMA };
      if (rama) cuerpo.branch = rama;
      const r = await fetch(API, { method: 'PUT', headers: { ...cabeceras(), 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) });
      if ((r.status === 409 || r.status === 422) && intento < 3) return guardar(intento + 1); // alguien guardó justo antes: se reintenta encima
      if (!r.ok) throw new Error(errorGithub(r.status));
      items = items.filter((o) => o.estado !== 'quitar');
      for (const o of items) { if (cambios.has(o.id)) { o.orig = huella(o); o.estado = 'normal'; } }
      cambios.clear(); pintar();
      aviso(`✓ Guardado (${partes.join(', ')}). Precios, épocas, archivados y quitados se ven en la tienda en 1 o 2 minutos; si no lo ves, recarga la página.`
        + (agregados ? ' Los agregados aparecen con su foto y su ficha en unos 10 minutos: la computadora de la tienda los arma sola.' : '')
        + (total < n ? ` ${n - total} ya no estaban en el archivo y no se guardaron.` : ''), 'ok');
    } catch (e) {
      aviso('No se guardó: ' + e.message + '. Tus cambios siguen aquí; vuelve a intentar.', 'mal');
      botonGuardar();
    }
  }
  $('#guardar').addEventListener('click', () => guardar());

  // ── Clave ──
  $('#guardar-clave').addEventListener('click', async () => {
    const v = $('#token').value.trim();
    if (!v) { aviso('Pega primero tu clave de GitHub.', 'info'); return; }
    localStorage.setItem(CLAVE, v); $('#token').value = '';
    const pendientes = new Map(cambios);
    try { await cargar(); } catch (e) { aviso(e.message, 'mal'); }
    // lo que ya habías cambiado antes de poner la clave no se pierde
    for (const [id, o] of pendientes) {
      const x = items.find((i) => i.id === id);
      if (x) { Object.assign(x, { sin: o.sin, con: o.con, disp: o.disp, temp: o.temp, vis: o.vis, estado: o.estado }); cambios.set(id, x); }
      else if (o.estado === 'nuevo') { items.push(o); cambios.set(id, o); }
    }
    pintar();
  });
  $('#olvidar-clave').addEventListener('click', () => { localStorage.removeItem(CLAVE); permiso = false; marcarClave(null); pintar(); aviso('Clave borrada de este teléfono.', 'info'); });
  window.addEventListener('beforeunload', (e) => { if (cambios.size) { e.preventDefault(); e.returnValue = ''; } });

  if (!REPO) { aviso('Falta «repoGithub» en config.js: sin eso no se sabe dónde guardar.', 'mal'); }
  cargar().catch((e) => { $('#cuenta').textContent = ''; aviso(e.message, 'mal'); });
  // 1-dic: la lista de 24.063 perfumes se baja al abrir la página, no al tocar «Agregar»: la primera búsqueda no espera.
  cargarIndice().then(() => pintarAgregar()).catch(() => {});
})();
