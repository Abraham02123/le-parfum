// ─────────────────────────────────────────────────────────────────────────────
//  CONFIGURACIÓN DE LA TIENDA — lo único que hay que tocar para personalizarla.
// ─────────────────────────────────────────────────────────────────────────────
window.TIENDA_CONFIG = {
  nombre: 'Le Parfum',                           // nombre de tu tienda
  lema: 'Fragancias originales · Árabes, de diseñador y de nicho',
  moneda: 'MXN',                                 // COP, MXN, PEN, CLP, ARS, USD, EUR…
  idioma: 'es-MX',                               // es-CO, es-MX… cambia el formato del precio

  // Número de WhatsApp donde recibes los pedidos: código de país + número, sin «+» ni espacios.
  // Ejemplo Colombia: '573001234567'. Vacío = no se muestra el botón de WhatsApp.
  whatsapp: '528135905000',                        // 52 81 3590 5000 (26-nov)

  // Cuenta de Instagram, sin «@». Vacío = no se muestra el botón de Instagram (28-nov).
  instagram: 'leparfum_mty',

  // Base de datos en la nube (Supabase, plan gratis). VACÍO = MODO DEMOSTRACIÓN:
  // todo se guarda solo en el navegador donde abres la página (sirve para probar, no para vender).
  supabaseUrl: '',
  supabaseKey: '',          // la clave «anon / public» (es pública a propósito; la seguridad la ponen las reglas del esquema)

  // Contraseña del panel SOLO en modo demostración. Con Supabase se entra con correo y contraseña reales.
  claveDemoAdmin: 'demo123',

  // Pago en línea: queda apagado hasta saber el país (Mercado Pago, Wompi, Stripe…).
  // Mientras sea null, el pago es contra entrega.
  pagoEnLinea: null,

  // Pago por transferencia: escribe cómo te pagan (p. ej. 'Nequi o Bancolombia, te enviamos los datos').
  // Vacío = no se ofrece; el cliente solo ve «contra entrega».
  transferencia: '',

  // true = junto a cada precio se avisa que es de referencia y que se confirma por WhatsApp.
  // Ponlo en false cuando hayas cargado tus precios reales.
  preciosReferencia: false,                      // 27-nov: los precios ya son los tuyos (con caja / sin caja)

  // Precios, disponibilidad y épocas del año que cambias desde el celular (27-nov): el archivo precios.csv de la
  // tienda, que editas en precios.html (instrucciones en GUIA_PASOS.md). La tienda lo lee cada vez que alguien la abre.
  // Columnas: id · marca · nombre · sin caja · con caja · disponible · temporadas · visible.
  // Vacío = la tienda usa los precios de catalogo.js. (También acepta el enlace de una hoja de Google.)
  hojaCatalogo: 'precios.csv',
  // Dónde guarda precios.html los cambios: tu repositorio de GitHub (usuario/nombre). Si mueves la tienda a otra
  // cuenta, cambia esto y crea una clave nueva para esa cuenta.
  repoGithub: 'Abraham02123/le-parfum',
  // Pedidos (1-dic): van en OTRO repositorio, PRIVADO, porque llevan nombres y teléfonos de clientes (la tienda es
  // pública). Lo abre pedidos.html con la misma clave del teléfono; la clave debe tener acceso también a este.
  repoPedidos: 'Abraham02123/le-parfum-pedidos',

  // Contador propio de visitas (1-dic): dirección del contador en Cloudflare (contador/worker.js). Vacío = no se cuenta nada.
  // Lo que junta se ve en estadisticas.html. Los teléfonos con la clave de GitHub puesta no se cuentan (ver contar.js).
  contadorUrl: '',

  // Promoción por cantidad (30-nov). El aviso sale arriba de la tienda desde «anunciar»; el descuento se aplica solo en
  // el carrito y en el mensaje de WhatsApp entre «desde» y «hasta» (ambos días incluidos); pasado «hasta» todo
  // desaparece solo. escalones = [perfumes, % de descuento]: con 5 o más se queda el último. null = sin promoción.
  promo: {
    nombre: 'Promoción de diciembre',
    anunciar: '2026-11-30', desde: '2026-12-01', hasta: '2026-12-31',
    escalones: [[2, 10], [3, 15], [4, 20]],
  },
};
