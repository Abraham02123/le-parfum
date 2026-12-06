# Tienda de perfumes — cómo usarla

Catálogo de perfumes (los que están con `visible = si` en `precios.csv`; empezó con 500) con foto del frasco, buscador que perdona errores de escritura, categorías
(mujer, hombre, unisex, árabes, diseñador, nicho), filtros (familia de aroma, marca, precio;
concentración y tamaño aparecen solos cuando se cargan esos datos), orden (destacados, más populares, precio, novedades, nombre), ficha con «cómo huele», notas y
parecidos, carrito y pedido. Lo agotado se sigue mostrando, pero desde el 5-dic la versión que no hay (con caja o sin caja) sale en gris y no se
puede elegir (interruptor `SE_PUEDE_ENCARGAR` en `logica.js`; en `true` vuelve el «por encargo» de antes).

Costo: **0**. No se instala nada: son archivos sueltos que abre cualquier navegador.

**Promoción por cantidad (30-nov, pedido del dueño: «en todo diciembre llévate 2 perfumes con 10 % de descuento, 3 con
15 % y 4 con 20 %»).** Se configura en `config.js` → `promo` (fechas y escalones; `promo: null` la quita). Desde
`anunciar` (30-nov) sale una banda arriba de la tienda; del `desde` al `hasta` (1 al 31 de diciembre) el carrito y el
mensaje de WhatsApp muestran subtotal, descuento, «te ahorras $X (Y %)» y total rebajado (también junto al total del
paso de pedido); antes del 1-dic el carrito ya le enseña al cliente cuánto pagaría y cuánto se ahorraría con lo que lleva; cuenta perfumes (unidades), con caja o sin caja; con
5 o más se queda el 20 %. Pasado `hasta` todo desaparece solo. La imagen que sale al compartir el enlace también
cambia sola (`imagen_compartir.sh`: `img/compartir_diciembre_2.jpg` en esas fechas, `img/compartir_fragancias_2.jpg` el
resto); `reconstruir.sh` vuelve a publicar cuando la fecha la cambia. Ninguna de las dos dice ya «500 perfumes».
Desde el 5-dic las arma `python -I datos/imagen_compartir.py` con los colores del logo (azul marino #0B1140 y dorado
#CFA14C) a partir de `datos/fuente_compartir.jpg`; para cambiar un texto o un color se edita ese guion y se vuelve a correr.
Si se cambia la imagen, cambiar también su nombre (`_3`…): WhatsApp guarda la vista previa por dirección.

👉 **Los pasos para ponerla en internet, uno por uno, están en `GUIA_PASOS.md`.**

## Las tres maneras de funcionar (se elige sola según `config.js`)

| modo | cuándo se activa | qué pasa con un pedido | inventario |
|---|---|---|---|
| **demostración** | `config.js` sin WhatsApp ni base de datos | se guarda solo en el navegador de quien lo hizo; arriba sale «Modo de prueba» | baja solo en ese navegador |
| **WhatsApp** (recomendado para empezar) | `whatsapp` con tu número | al confirmar, al cliente se le abre WhatsApp con el pedido ya escrito y te lo manda | no baja solo: lo ajustas tú con el editor de precios (abajo) |
| **base de datos** (Supabase, gratis) | `supabaseUrl` y `supabaseKey` rellenos | queda guardado en tu panel, con su estado | baja solo con cada venta; cancelar lo devuelve |

## Publicarla (GitHub Pages, gratis)

```
bash publicar.sh
```
La primera vez pide haber entrado a GitHub con `gh auth login`. Crea el sitio
`https://TU-USUARIO.github.io/tienda-perfumes/`, que abre cualquiera desde el móvil o el ordenador.
Cada vez que se vuelve a correr sube los cambios; la tienda se actualiza en 1-2 minutos.

## Cambiar precios, disponibilidad y épocas desde el celular (`precios.html`)

Desde el 27-nov ya no hay hoja de Google (el dueño no tiene espacio en Google). Todo vive en **`precios.csv`**,
dentro de la propia tienda: `id, marca, nombre, sin caja, con caja, disponible, temporadas, visible`.

- **Disponibilidad**: `con caja`, `sin caja`, `con y sin caja` o `no disponible`. Desde el 5-dic
  (orden del dueño) la versión que no hay sale en gris y no se puede elegir; un perfume «no disponible» se ve con
  las dos en gris y sin botón de pedir. Antes decía «te lo conseguimos en 2 días a 1 semana» y se podía pedir igual.
- **Temporadas** (épocas del año): una o varias de `Primavera / Verano / Otoño / Invierno` (o `todo el año`).
  Las iniciales las calcula `datos/armar_catalogo.py` con los 5 olores principales de cada perfume: frescos y
  cítricos → primavera y verano; vainilla, ámbar, cuero, tabaco → otoño e invierno; en medio → primavera y otoño;
  floral → suma primavera. Es una estimación: lo que diga `precios.csv` manda.

**Cómo se edita:** la dirección de la tienda + `precios.html` (p. ej. `https://abraham02123.github.io/le-parfum/precios.html`).
Busca el perfume, cambia lo que quieras y pulsa «Guardar N cambios». La página guarda `precios.csv` directo en
GitHub (sin computadora) y la tienda lo muestra en 1-2 minutos. Necesita una **clave de GitHub** que se crea una
sola vez (pasos en `GUIA_PASOS.md`, Paso 4); la clave queda solo en el navegador del teléfono, nunca en el código.
Sin clave, la página deja ver pero no guardar.

Por dentro: la tienda (`datos.js`) y las páginas fijas de cada perfume (`ficha.js`) leen `precios.csv` cada vez
que alguien las abre (si no responde en 4 segundos o trae menos de la mitad de los perfumes, usan `catalogo.js`).
Al guardar, `precios.js` baja la versión más reciente y solo reescribe las filas cambiadas, firmando como
«Le Parfum <tienda@localhost>» (el repositorio es público: nunca un correo personal). `publicar.sh` trae esos
cambios (`git pull`) antes de armar nada. No cambiar la columna `id`; una fila con un id que no existe se ignora.

**Agregar, quitar y archivar (27-nov).** `precios.csv` decide QUÉ perfumes hay en la tienda:
- **+ Agregar** (pestaña): busca entre los 24.063 perfumes de la fuente (`buscador_perfumes.json`, lo escribe
  `armar_catalogo.py`) y agrega una fila con precio y épocas sugeridos y «no disponible» hasta que el dueño diga.
  **Desde el 30-nov 17:00 el precio sugerido es el de la regla** (antes era el escalón del 27-nov): si el perfume ya
  está en `precios.csv`, su precio de ahí; si está en la lista de 131 marcas, la regla sobre esa referencia; si no, la
  regla sobre la referencia estimada por su marca (`calcular_precios.estimador_por_marca`, la misma cuenta del recálculo).
- **Herramientas del editor (30-nov)**: buscar también por número; filtros por marca (con cuántos tiene), disponibilidad,
  «frente al precio de la regla» (igual / distinto / sin referencia) y rango del precio con caja; ordenar del más barato
  o de la A a la Z; «Limpiar filtros». Cada perfume enseña el **precio de la regla vigente** (calculado en `precios.js`
  con las mismas constantes que `calcular_precios.py`; `pruebas.js` comprueba que coinciden) y, si tiene otro, el botón
  «Poner el precio de la regla», que solo cambia las casillas: se aplica al pulsar Guardar.
- **Archivar**: `visible` = no. Deja de verse al instante y queda en la pestaña «Archivados» con sus precios.
- **Quitar**: borra la fila (el historial de GitHub la guarda). Deja de verse al instante.
- La tienda y las fichas esconden lo que no está en `precios.csv` o está archivado (`aplicarHoja(…, {soloHoja:true})`).
- Un perfume **agregado** necesita foto, notas, descripción y página: los arma esta computadora.
  `reconstruir.sh` (tarea programada **LeParfum_Reconstruir** cada 5 minutos, sin ventana, vía `reconstruir.vbs`)
  mira si llegó un guardado desde el celular y, si llegó, corre `publicar.sh`, que llama a `datos/armar_catalogo.py`
  (baja la foto que falte) y regenera las páginas. Registro: `datos/reconstruir.log`. Si la carpeta tiene cambios
  sin publicar no toca nada; si falla deja `reconstruir.pendiente` y reintenta. **Si la computadora está apagada,
  el agregado se ve recién cuando se prenda** (los precios, archivados y quitados no dependen de ella).
- `armar_catalogo.py` ya NO añade filas a `precios.csv` (antes lo hacía y deshacía cada «quitar»).

El panel (`admin.html`) descarga y sube la misma tabla en CSV, con las mismas columnas.

- **Lectura segura de la lista (1-dic noche):** la página lee `precios.csv` «en crudo» y calcula su huella (sha) ella
  misma. Antes usaba la forma normal de GitHub, que devuelve el archivo **vacío** cuando pasa de 1 MB (hoy 0,77 MB y
  crece con los perfumes de los pedidos): guardar tras una lectura vacía habría borrado la lista. Si llega vacía o sin
  la columna `id`, no se guarda nada y avisa.

## Pedidos (`pedidos.html`, 1-dic)

Para anotar los pedidos que les hacen **en persona, por WhatsApp directo o desde la página**, y no perder cuál falta
conseguir o cobrar. Se abre desde `precios.html` («Pedidos →») o en `…/le-parfum/pedidos.html`.

- **Dónde se guardan:** en el repositorio **privado** `Abraham02123/le-parfum-pedidos` (`pedidos.json`; las fotos
  tomadas con el teléfono en `fotos/`). No en la tienda, que es pública: ahí cualquiera vería nombres y teléfonos.
- **La clave:** la misma de `precios.html`, pero hay que darle permiso UNA vez sobre el repositorio nuevo:
  github.com/settings/personal-access-tokens → la clave → Edit → Repository access → agregar `le-parfum-pedidos`
  → Contents: Read and write → Update. La clave no cambia; se hace con la de cada teléfono.
- **Cualquier perfume:** se busca entre los de la tienda (con su precio) y entre los 24.063 del buscador (con su
  foto); si no aparece, «Agregar tal como lo escribiste». A esos la computadora les busca foto en Amazon México
  cada 5 minutos (`datos/fotos_pedidos.py`, lo llama `reconstruir.sh`); también se puede tomar una con el teléfono.
- **Pedidos de la página:** se copia el mensaje de WhatsApp que manda el cliente y «Leer mensaje» llena perfumes,
  caja, precios, nombre y descuento solo. No se capturan automáticamente (la página no tiene servidor).
- **Estados (un botón cada uno):** ❓ no sabemos si lo conseguimos · 📝 sí se consigue, falta pedirlo · 🚚 ya viene
  en camino · 📦 lo tenemos, falta que pague · 💵 pagado, falta entregar · ✅ entregado · ✖ cancelado. Arriba: cuántos
  pendientes, cuánto falta cobrar y cuántos sin saber. «Avisarle por WhatsApp» arma el mensaje según el estado.
- **Varios perfumes en un pedido, cada uno con su estado (1-dic):** cada perfume tiene su propia lista «Cómo va»; el
  pedido entero va según el perfume más atrasado (los cancelados no cuentan). Los 7 botones cambian TODOS los perfumes
  del pedido a la vez. «Falta cobrar» descuenta lo que ya está pagado o entregado. Los pedidos guardados antes de este
  cambio se leen poniendo a cada perfume el estado que tenía el pedido. Antes: un solo estado por pedido (volver:
  `git revert aa982bb`).
- Si dos personas guardan a la vez, la página relee y vuelve a aplicar el cambio (hasta 4 veces): no se pisan.
- **Todo perfume pedido queda guardado en tu lista (1-dic noche, orden del dueño):** cada 5 minutos la computadora
  (`datos/pedidos_a_base.py`, lo llama `reconstruir.sh`) mira los perfumes de los pedidos. Si uno no está en
  `precios.csv`, lo agrega **archivado** (visible = no, «no disponible»): queda en «Archivados» de Perfumes y precios
  con su precio sugerido, y con un toque («restaurar») pasa a la tienda. No se muestra solo porque un pedido dice que
  alguien lo quiere, no que tú lo tengas. Si vino de internet, su ficha (foto, notas, año) se guarda también en
  `datos/extra_internet.json`. Los escritos a mano se buscan en internet una vez: solo se guardan si sale **una sola**
  ficha que coincide entera con lo escrito (no se adivina). Cada perfume revisado queda marcado (`en_lista`) y no se
  vuelve a revisar: si lo quitas de tu lista, no regresa solo. En el pedido se ve «· ya guardado en tu lista
  (archivado)». Volver: quitar la línea de `pedidos_a_base.py` en `reconstruir.sh`.
- **Escrito a mano y dudoso → eliges con un toque (2-dic).** Si la computadora no encuentra UNA sola ficha que coincida entera con lo escrito, no adivina: deja hasta 4 opciones bajo el perfume («¿Cuál es? Tócalo y se guarda en tu lista»). Al tocar una, el perfume queda con su nombre original y en ≤5 minutos entra a la lista, archivado. Fotos de archivados: se piden directo a la fuente (4.475 de 4.912 no tienen foto guardada; antes cada una fallaba primero).
- **Búsqueda más rápida (1-dic noche):** la lista de 24.063 perfumes se baja al abrir la página (antes al tocar «Nuevo
  pedido» o «+ Agregar»); con menos de 5 resultados se suman los que se escriben **casi igual** (una letra mal; dos en
  palabras de 7 o más), marcados «¿quisiste decir este?»: «channel blue» → Bleu de Chanel, «creed aventis» → Aventus
  (~25 ms por tecla medido en la computadora); y si la lista no tiene **nada**, a los 2 segundos de dejar de escribir
  se busca en internet solo (una vez por texto y como mucho una cada 20 s, por el freno de Amazon). Igual en Perfumes
  y precios.

## Buscar en internet cualquier perfume (`pedidos.html` y `precios.html`, 1-dic)

Para el perfume que **no está entre los 24.063** de la lista (la lista llega hasta 2024): al buscarlo aparece el botón
«🌐 Buscar … en internet». Suele contestar en **menos de medio minuto** (1-dic noche: la computadora mira cada 3 segundos, antes 8,
durante 4,5 de cada 5 minutos, preguntando a GitHub «¿cambió algo?»: si no cambió no se baja nada ni se gasta cupo;
el celular revisa cada 2 s, antes 4; cada búsqueda tarda 5-9 s, antes 14-21 s). Trae:

- **La ficha** de Fragrantica (la enciclopedia de perfumes), **igual que en el catálogo**: foto, marca, año, familia,
  concentración, temporadas, notas de salida, corazón y fondo **en español**, «lo que más se siente» y la descripción.
  Sale del mismo código que arma el catálogo (`datos/presentar.py`). Se encuentra por Bing o por la lista de la marca
  en Fragrantica; dice si ya estaba en tu lista o es nuevo.
- **Precios leídos en ese momento** en **Liverpool, Sephora México y Amazon México**, con enlace a cada producto y su
  tamaño; los que no son el mismo perfume dicen «parecido, no igual», y los agotados «(agotado)».
- **Precio sugerido con tu regla** (la de `calcular_precios.py`). Orden de qué precio manda (1-dic): **1)** el tuyo de
  `precios.csv` si ya lo vendes (y aparte «con tu regla sobre el mercado de hoy saldría…»); **2)** Liverpool, el
  mismo perfume; **3)** Sephora, el mismo; **4)** tu lista de 131 marcas; **5)** el promedio de esa marca en tu
  tienda; **6)** Amazon, avisando que es poco fiable; **7)** al final, un parecido. Las tiendas físicas pesan más que
  Amazon. Dentro de una tienda gana: el mismo perfume, frasco antes que kit, la misma concentración, el título más
  limpio, el tamaño más cerca de 100 ml.
- **Enlaces ya escritos** a Mercado Libre, Google Shopping, Walmart, Sanborns, Coppel, Suburbia, Bodega Aurrera,
  Soriana, Sam's y Costco. Esas tiendas bloquean la lectura automática (medido 1-dic: Mercado Libre 403, Coppel 403,
  Suburbia manda a iniciar sesión, Bodega Aurrera y Sam's devuelven página de bloqueo, Costco pide JavaScript, Soriana
  no tiene buscador legible, Google pide JavaScript, Parfumo 403). Saltarse esos bloqueos no se hace.

**Botón por producto (1-dic).** Cada producto de tienda se intenta reconocer como un perfume de Fragrantica (por la
marca escrita en el título, la lista de esa marca y las palabras del nombre; a igual número de palabras gana el de
palabras más largas, y la misma concentración: el «Sauvage» EDT no sale como el EDP). Si se reconoce, la fila del
producto dice «Es Marca Nombre» y lleva el **mismo botón** que la ficha («Agregar a la tienda» o «+ con caja / + sin
caja»), con el **nombre original de Fragrantica**, su foto, notas y **su propio precio sugerido** (con los productos que
son ese perfume). Hasta 8 fichas así por búsqueda; salen cortas, con las notas plegadas. Sin botón quedan: los sets y
colecciones (nombran varios perfumes) y los títulos ambiguos (Bond No. 9 «Gold» puede ser Dubai Gold, Gold Coast o Gold
Street): mejor sin botón que con el perfume equivocado.

**Sephora: límite conocido.** En algunas marcas (Dior) la página del producto muestra solo un tamaño por visita y
cambia entre visitas (100 ml una vez, 200 ml la otra): puede faltar un tamaño. Sephora no vende marcas árabes.

**Fotos (1-dic):** se comprobó la foto de **los 24.080 perfumes** de la lista en la fuente: **0 sin foto**. Los 189 del
catálogo tienen su foto guardada; en Precios, si falta la guardada, se usa la de la fuente.

Después: en Pedidos, «+ con caja / + sin caja» lo mete al pedido con el precio sugerido (o «Agregar con este precio»
si no hay ficha). En Precios, «Agregar a la tienda» lo deja como los demás nuevos (visible, no disponible) y al
**Guardar** escribe la ficha en `datos/extra_internet.json` ANTES de `precios.csv`; `armar_catalogo.py` la lee igual
que `extra.json` (lo de `extra.json` manda). **Sin ficha de Fragrantica no se puede agregar a la tienda**, solo a pedidos.

Cómo funciona por dentro: el teléfono anota la búsqueda en `busquedas.json` del repositorio **privado** de pedidos;
la computadora la contesta (`datos/buscar_internet.py`, lanzado por `buscar_internet.sh` desde `reconstruir.sh`
cada 5 minutos, con su propio candado `buscar.lock`) y el teléfono pregunta cada 10 s, hasta 7 min. La misma
búsqueda en los últimos 2 días sale al instante. **La computadora tiene que estar prendida.** Para respuestas en
~1 minuto: doble clic a `CREAR_TAREA_BUSCAR.bat` (crea la tarea `LeParfum_Buscar`; se quita con
`schtasks /delete /tn LeParfum_Buscar /f`). Probar a mano: `python datos/buscar_internet.py --probar "texto"`.
Registro: `datos/buscar_internet.log`. Volver atrás: `git revert 8ffd46d 7ab7039 2643832` (Sephora, ficha como el catálogo, ficha por marca) y, para quitar todo, también `f97a83b ab161f0`; después `bash publicar.sh`.

## Estadísticas (`estadisticas.html`, 1-dic)

Quién entra a la tienda, cuántas veces, de dónde llega, qué perfumes abre, qué busca (y qué busca y no encuentra), qué
agrega al carrito y qué pedidos manda por WhatsApp. Se abre desde `pedidos.html` («Estadísticas →»).

- **Cómo se junta:** `contar.js` (en la tienda y en cada página de perfume) manda cada acción al **contador**, un
  programa gratis en Cloudflare (`contador/worker.js`) que la guarda en una base de datos de Cloudflare (D1). No guarda
  nombres, teléfonos ni nada de lo que la persona escribe en el formulario; a cada navegador le da un número al azar.
- **No los cuenta a ustedes:** el navegador que tiene puesta la clave de GitHub (la de precios/pedidos) no manda nada.
  En otro navegador (por ejemplo el de Instagram), abrir una vez la tienda con `?nocontar` al final de la dirección;
  `?contar` lo vuelve a encender.
- **Quién lo ve:** `estadisticas.html` pide los datos con la misma clave de GitHub; el contador pregunta a GitHub si
  esa clave puede abrir `le-parfum-pedidos` y, si no, no da nada.
- **Encenderlo / apagarlo:** `contadorUrl` en `config.js`. Vacío = la tienda no manda nada (así estaba antes del 1-dic).
- **Publicar el contador** (una vez, desde esta computadora; la herramienta está en `D:/ai-tools/wrangler`):
  `wrangler login` → `wrangler d1 create leparfum-contador` (poner el `database_id` en `contador/wrangler.toml`) →
  `wrangler d1 execute leparfum-contador --remote --file contador/schema.sql` → `wrangler deploy` (dentro de
  `contador/`) → poner la dirección `https://leparfum-contador.<cuenta>.workers.dev` en `contadorUrl`.
- **Límites gratis de Cloudflare:** 100.000 acciones por día y 5 GB guardados; la tienda está muy lejos de eso.

## Lo de antes: el panel

Panel (`admin.html`) → «Perfumes e inventario» → **Descargar hoja de precios y disponibilidad** → abrirla en
Excel → cambiar las columnas `sin caja`, `con caja`, `disponible`, `temporadas` o `visible` (si/no) → guardar
como CSV → **Subir hoja corregida**. Antes de aplicar dice cuántos cambian y qué filas tienen error.

- En modo **base de datos** el cambio lo ven los clientes al instante.
- En modo **WhatsApp** el cambio queda en tu navegador: «Descargar catalogo.js para publicar», reemplazar ese
  archivo en esta carpeta y `bash publicar.sh` (o mandárselo a Claude y lo hace él).

## Qué hace cada cosa

| archivo | qué es |
|---|---|
| `config.js` | tus datos: nombre, lema, moneda, WhatsApp, datos de transferencia, conexión a la base. **El único archivo a tocar** |
| `catalogo.js` | los 500 perfumes (lo genera `datos/armar_catalogo.py`; no editar a mano) |
| `img/` | una foto por perfume (`<número>.webp`) y la imagen que sale al compartir el enlace |
| `index.html` · `tienda.js` · `estilos.css` | la tienda que ven los clientes |
| `admin.html` · `admin.js` · `admin.css` | tu panel privado |
| `logica.js` | buscador, filtros, orden, reparto existencias / encargo |
| `datos.js` | guarda y lee según el modo |
| `supabase/esquema.sql` | la base de datos y sus reglas de seguridad (probado contra Postgres de verdad el 26-nov) |
| `supabase/semilla.sql` | carga los 500 perfumes en la base (se puede correr dos veces sin duplicar) |
| `publicar.sh` | sube la tienda a internet |
| `generar_paginas.js` | una página fija por perfume y por marca (`p/`), `sitemap.xml` y `404.html`; lo corre `publicar.sh` con la dirección pública. Por qué: Google no lee lo que va tras «#p=», y al compartir un perfume la vista previa lleva su foto |
| `pruebas.js` | `node pruebas.js` → 40 comprobaciones automáticas (también las corre `publicar.sh`) |
| `versionar.js` | pone a cada estilo y programa una marca de su contenido (`tienda.js?v=…`) para que nadie vea una copia vieja guardada en su navegador; lo corre `publicar.sh` |

## De dónde salen los 500 y qué hay que saber

- **Lista**: los 460 perfumes con más votos de Fragrantica más 40 árabes populares (para que la sección
  árabe tenga 45 y no 5). Los votos son de una copia de 2024 y solo ordenan «Más populares»; no se muestran.
- **Notas y acordes** traducidos al español. **Licencia de esa copia de datos**: uso no comercial
  (CC BY-NC-SA 4.0). Las notas de un perfume son información pública que publican las propias marcas, pero
  si la tienda crece conviene reescribir las descripciones con texto propio.
- **Fotos**: las del frasco que publican las marcas (las mismas que muestra Fragrantica), guardadas aquí en
  formato liviano (6,5 MB las 500). Es práctica común en tiendas de perfumes; el pie de página lo aclara.
- **Precios** (29-nov, regla del dueño; reemplaza los escalones del 27-nov): porcentaje del precio al que la gente
  lo compra en general. Ese precio de referencia (columna `precio promedio`) = 65 % Liverpool (`datos/precio_tienda.py`)
  + 35 % Amazon México (`datos/precio_amazon.py`, la mediana de los anuncios del mismo perfume y tamaño; petición
  simple de 1-3 s por búsqueda, ~30 min los 624). Si solo hay un lado, ese lado vale el 100 %. Solo se promedia el
  MISMO tamaño (el de Liverpool; si no, 100 ml). No entran: Palacio de Hierro (descartado 29-nov 13:20, responde
  «prohibido» a los programas; `precio_palacio.py` queda guardado), tienda oficial, Mercado Libre, Walmart, Sam's
  (bloquean) y Google Shopping (exige JavaScript, no trae precios en la página).
  🔴 29-nov 20:06 («baja el porcentaje de ambos en un 5%»): con caja 70 % → 45 % (máx 3.150), sin caja 40 % → 25 % (máx 1.750);
  mín 700/550 igual. Reemplaza los 75→50 / 45→25 citados abajo.
  🔴 30-nov 16:20 (orden del dueño: «actualiza los precios… no toques los que ya se han modificado… con información
  real»): su Excel «Catalogo_Transparente_Reales_vs_Aproximados_131_Marcas» pasó a `datos/precio_lista_131_marcas.csv`
  (8.869 perfumes; `real` = precio visto en una tienda, `aproximado` = su tabulador de marca y concentración). En
  `calcular_precios.py` (`USAR_LISTA_131 = True`) los `real` entran como «otra tienda» (Liverpool y la lista del 29-nov
  mandan antes) y los `aproximado` reemplazan la referencia estimada (`estimado de` = «aproximado lista 30-nov»). Se
  aplicó SOLO a las 4.550 filas que seguían con el precio de la fórmula; las 549 con Liverpool, con la lista del 29-nov o
  cambiadas a mano quedaron idénticas. Volver atrás: `USAR_LISTA_131 = False` y la copia
  `D:/tienda-copias/precios_20261130_1617_antes_lista_131.csv`.
- **30-nov 16:50 · lo exhibido NO se modifica (orden del dueño).** La lista de 131 marcas había cambiado 6 perfumes
  exhibidos (Deseo, Invictus Onyx, Emporio Armani Lui, Chrome United, Miu Miu y una columna interna de La Nuit Trésor
  Musc Diamant): se devolvieron EXACTOS a como estaban a las 11:41. Desde ahora `calcular_precios.py` tiene
  `PROTEGER_EXHIBIDOS = True`: un recálculo solo cambia archivados; las filas con `visible = si` quedan como estaban.
  Su precio lo cambia el dueño desde el celular.
  Regla base vigente (29-nov 18:52, corregida 20:06): con caja 70→45 %, sin caja 40→25 %, de 1.000 a 7.000; mín 700/550,
  máx 3.150/1.750. Los «75→50 / 45→25» y «3.500» de abajo son la versión anterior.
  🔴 VIGENTE DESDE 29-nov 19:40 (orden del dueño: «mejor solo precio Liverpool… es el 100% liverpool»): la referencia es
  SOLO Liverpool; Amazon se guarda en `precio amazon` y la página lo muestra como dato, pero NO entra en la cuenta
  (`SOLO_LIVERPOOL = True` en `datos/calcular_precios.py`; en False vuelve todo lo de abajo: peso de Amazon y % por gama).
  Precio = regla base sobre Liverpool (75→50 % con caja, 45→25 % sin caja, de 1.000 a 7.000; mín 700/550, máx 3.500/1.750).
  Sin Liverpool (solo Amazon o ninguna tienda): promedio de Liverpool de su marca mezclado con la mediana general, con la
  regla base encima. Lo que sigue describe la lógica ANTERIOR (apagada):
  Regla del 29-nov 18:52 (corrige la de 18:15; costo 350 con caja, 280 sin caja). Base: con caja 75 % de ese precio en 1.000
  o menos, bajando parejo hasta 50 % en 7.000; sin caja 45 % → 25 %. Nunca menos de 700 / 550 (el doble del costo) ni más
  de 3.500 / 1.750 (lo que da 7.000). Sin Amazon (o con Amazon descartado por valer menos de la mitad que Liverpool): no se
  promedia; se toma el porcentaje de VENTA de su gama (gama = precio en Liverpool: hasta 2.000, 2.001-4.000, 4.001+), que
  sale de los perfumes con las dos tiendas: precio nuestro ÷ Liverpool, promediado (columnas `factor gama` con caja y
  `factor gama sin caja`); precio = Liverpool × ese %. Suavizado (decisión del dueño 29-nov 19:10): el % de cada gama vale
  exacto en la mediana Liverpool de sus perfumes con las dos tiendas (`ancla gama`) y entre anclas cambia parejo, para que
  no haya saltos (antes 4.000 → 2.450 y 4.001 → 1.850); en 1.000 y 7.000 los puntos son la regla base, así el % cambia con
  cada peso («paulatino, nunca un mismo porcentaje», 29-nov 19:15) y el precio nunca baja al subir Liverpool (`sin_bajar`).
  `SUAVIZAR_GAMAS = False` vuelve al % fijo por gama. Meta, no regla: en promedio 6× el costo con caja y 4× sin caja.
  Sin ninguna tienda: «referencia estimada» = promedio de su marca mezclado con la mediana general (columnas `referencia estimada` y
  `estimado de`), × el % de venta de su gama. Antes (18:15): 85 %/+250 y 50 %/+125 por cada 1.000; antes aún: 75 %→40 % desde 6.500. Redondeo de 50 en 50: si faltan
  20 pesos o menos para el siguiente múltiplo se sube, si no se baja (1.680 → 1.700; 1.670 → 1.650). Cuentas
  exactas con fracciones en `datos/calcular_precios.py`, que escribe en `precios.csv` los dos precios, `ml`,
  `precio promedio`, los dos porcentajes y el precio de cada tienda (`precio liverpool`, `precio palacio`,
  `precio amazon`); no toca disponible, épocas ni visible. Para rehacerlo: `cd datos && python -I precio_tienda.py &&
  python -I precio_palacio.py && python -I precio_amazon.py && python -I calcular_precios.py` (lo ya bajado no se
  vuelve a pedir; `precio_amazon.py --sin-bajar` rehace la elección solo con lo guardado). Amazon tarda ~25 s por
  perfume (abre Edge sin ventana): ~4 h los 624. Los perfumes nuevos llevan el precio sugerido de `escalon()` hasta
  que se corra esto. Se siguen pudiendo cambiar uno por uno en `precios.html`.
- **Mililitros** (29-nov): columna `ml` de `precios.csv`, editable en `precios.html`; por defecto 100 (el tamaño
  estándar), o el tamaño de tienda con el que se calculó el precio.
- **Disponibilidad**: todos en `no disponible` al empezar → la tienda dice «te lo conseguimos en 2 días a
  1 semana». Se cambia en `precios.html`.
- **Carrito**: no se vacía al pulsar «Abrir WhatsApp» (el cliente puede volver y corregir); se vacía con
  «Vaciar carrito». El mensaje ya no lleva código de pedido.
- Fotos en el pedido (27-nov): se probó y se QUITÓ a pedido del dueño («déjalo como estaba, sin imagen»). El pedido va solo como texto, con un solo botón. El código está en el historial de git (commit 477e091) por si se quiere volver.
- **Modo base de datos (Supabase)**: todavía no conoce los dos precios ni la disponibilidad; usar `whatsapp`.

## Reglas que ya trae

- El precio de un pedido sale del catálogo o de la base, **nunca** del navegador del cliente (no se puede trucar).
- Un pedido de 5 cuando hay 3: se descuentan 3 y quedan **2 por encargo**; el panel los cuenta aparte.
- Cancelar un pedido devuelve al inventario **solo** lo que se había descontado. Un cancelado no se reabre.
- Pago: contra entrega siempre; **transferencia** si rellenas `transferencia` en `config.js` (banco, número, titular).

## Lo que todavía NO tiene

- **Pago con tarjeta en línea**: depende del país (Mercado Pago, Wompi, Stripe…); cobran ~3-4 % por venta.
  Sale como «Próximamente».
- **Aviso por correo** al dueño (el aviso es por WhatsApp).

## Si ya tenías creada la base de datos antes del 26-nov

Volver a correr `supabase/esquema.sql` entero: añade las columnas nuevas (acordes, votos, año) y permite el
pago por transferencia. No borra nada.

**29-nov 21:53 · Precio de la lista del dueño.** Si el sistema no encontró el precio de Liverpool, se usa el de la lista que trajo el dueño (`datos/otras_tiendas_lista_dueno_20261129.txt` → `datos/precio_otras_tiendas.py` → `datos/precio_otras_tiendas.csv`; orden Liverpool > Sears > Suburbia > Sanborns > Coppel > Soriana > Sam's > Costco > Bodega Aurrera), con la misma regla 70→45 / 40→25. «Pack de 2» = precio entre 2. Si la lista no tiene precio, sigue estimado por marca (el promedio de marca ya cuenta esos precios). Columnas `precio otra tienda` y `otra tienda`; filtro «Precio de tu lista». Volver atrás: `USAR_OTRAS_TIENDAS = False` y `MARCA_CON_OTRAS = False` en calcular_precios.py.
