// Contador propio (1-dic): manda al contador de Cloudflare (contador/worker.js) cada cosa que hace un visitante,
// para verla en estadisticas.html. No guarda nombres, teléfonos ni nada que la persona escriba en el pedido.
//
// NO cuenta a los dueños: si este navegador tiene guardada la clave de GitHub (la que se pone en pedidos o costos),
// o si alguna vez se abrió la tienda con «?nocontar» al final de la dirección (sirve para el navegador de Instagram
// o cualquier otro donde no se puso la clave). «?contar» lo vuelve a encender en ese navegador.
// Tampoco cuenta a los programas que abren la página solos (navigator.webdriver), salvo la prueba automática.
(function () {
  const C = window.TIENDA_CONFIG || {};
  const URL_CONTADOR = (C.contadorUrl || '').replace(/\/$/, '');
  const ls = (() => { try { return window.localStorage; } catch { return null; } })();
  const ss = (() => { try { return window.sessionStorage; } catch { return null; } })();
  const q = new URLSearchParams(location.search);
  if (ls) {
    if (q.has('nocontar')) ls.setItem('leparfum_nocontar', '1');
    if (q.has('contar')) ls.removeItem('leparfum_nocontar');
  }
  const prueba = !!(ls && ls.getItem('leparfum_contar_prueba'));
  const apagado = !URL_CONTADOR || (navigator.webdriver && !prueba)
    || !!(ls && (ls.getItem('leparfum_github_token') || ls.getItem('leparfum_nocontar')));
  const azar = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
  function id(almacen, clave, prefijo) {
    let v = almacen && almacen.getItem(clave);
    if (!v) { v = prefijo + azar(); if (almacen) almacen.setItem(clave, v); }
    return v;
  }
  const visitante = apagado ? '' : id(ls, 'leparfum_visitante', prueba ? 'PRUEBA-' : '');
  const sesion = apagado ? '' : id(ss, 'leparfum_sesion', prueba ? 'PRUEBA-' : '');

  function enviar(tipo, dato, extra, valor, mas) {
    if (apagado) return;
    const cuerpo = JSON.stringify({ v: visitante, s: sesion, t: tipo, d: dato == null ? null : String(dato).slice(0, 300),
      x: extra == null ? null : String(extra).slice(0, 120), n: valor == null ? null : valor, p: location.pathname, ...mas });
    // text/plain: así el navegador no hace la pregunta previa de permiso (CORS) y el envío sobrevive al cerrar la página.
    const b = new Blob([cuerpo], { type: 'text/plain' });
    if (!(navigator.sendBeacon && navigator.sendBeacon(URL_CONTADOR + '/e', b))) {
      fetch(URL_CONTADOR + '/e', { method: 'POST', body: cuerpo, keepalive: true, mode: 'no-cors' }).catch(() => {});
    }
  }

  // Lo que se escribe en el buscador se manda cuando la persona deja de escribir (1,5 s), y solo si cambió.
  let tBusca = 0, ultimaBusqueda = '';
  function buscar(texto, resultados) {
    clearTimeout(tBusca);
    texto = String(texto || '').trim();
    tBusca = setTimeout(() => {
      if (!texto || texto.toLowerCase() === ultimaBusqueda) return;
      ultimaBusqueda = texto.toLowerCase();
      enviar('busqueda', texto, resultados === 0 ? 'sin resultados' : null, resultados);
    }, 1500);
  }
  // Los filtros igual: se manda la combinación cuando deja de moverlos, y solo si es distinta de la anterior.
  let tFiltro = 0, ultimoFiltro = null;
  function filtros(descripcion, resultados) {
    clearTimeout(tFiltro);
    if (ultimoFiltro === null) { ultimoFiltro = descripcion; return; }   // la primera vez es como se abrió la página
    tFiltro = setTimeout(() => {
      if (descripcion === ultimoFiltro) return;
      ultimoFiltro = descripcion;
      if (descripcion) enviar('filtro', descripcion, null, resultados);
    }, 1500);
  }

  const Contar = (tipo, dato, extra, valor) => enviar(tipo, dato, extra, valor);
  Contar.buscar = buscar; Contar.filtros = filtros; Contar.apagado = apagado;
  window.Contar = Contar;

  // La visita: una por cada página abierta.
  const utm = q.get('utm_source') || q.get('ref') || '';
  enviar('visita', document.title, null, null, { r: document.referrer || '', u: utm,
    w: `${screen.width}x${screen.height}`, l: navigator.language || '' });

  // Clics a WhatsApp o Instagram (fuera del botón final del pedido, que se cuenta aparte como «pedido_enviado»).
  document.addEventListener('click', (e) => {
    const a = e.target.closest && e.target.closest('a[href]'); if (!a || a.id === 'whatsapp-listo') return;
    const h = a.getAttribute('href') || '';
    if (/wa\.me|whatsapp\.com/i.test(h)) enviar('contacto', 'WhatsApp', a.closest('[data-ficha], .ficha, .capa') ? 'desde una ficha' : null);
    else if (/instagram\.com/i.test(h)) enviar('contacto', 'Instagram');
  }, true);
})();
