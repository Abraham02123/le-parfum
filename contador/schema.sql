-- Contador propio de la tienda (1-dic): una fila por cada cosa que hace un visitante en la página.
-- Lo llena worker.js (POST /e) y lo lee estadisticas.html (GET /resumen, solo con la clave de GitHub de los dueños).
CREATE TABLE IF NOT EXISTS eventos (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  ts          INTEGER NOT NULL,   -- cuándo, en milisegundos desde 1970 (hora del servidor de Cloudflare, no del teléfono)
  visitante   TEXT,               -- número al azar guardado en el navegador del visitante: el mismo en cada visita
  sesion      TEXT,               -- número al azar que dura mientras la pestaña está abierta
  tipo        TEXT NOT NULL,      -- visita, ficha, busqueda, filtro, carrito, abrir_carrito, ir_pagar, pedido, pedido_enviado, quiz, favorito, compartir, contacto
  dato        TEXT,               -- el qué: nombre del perfume, lo buscado, el filtro…
  extra       TEXT,               -- detalle: id del perfume, con/sin caja…
  valor       REAL,               -- un número: precio, total del pedido, cuántos resultados dio la búsqueda
  pagina      TEXT,               -- la dirección dentro de la tienda (/, /p/123.html…)
  origen      TEXT,               -- de dónde llegó: Instagram, Google, Facebook, Directo / WhatsApp…
  ciudad      TEXT, region TEXT, pais TEXT,     -- aproximado, por la conexión de internet (lo da Cloudflare)
  dispositivo TEXT, navegador TEXT, pantalla TEXT, idioma TEXT
);
CREATE INDEX IF NOT EXISTS eventos_ts ON eventos(ts);
