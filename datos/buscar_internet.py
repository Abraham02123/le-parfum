# Buscar en internet un perfume que NO está en la base (1-dic, pedido del dueño: «se puede tener en el buscador… cualquier
# perfume que exista… conectado a internet… para cuando me pidan o quiera agregar cualquier perfume que no esté en la base
# de datos se pueda agregar fácil, y que también te incluya los precios disponibles en el mercado y dónde los venden»).
#
# Por qué existe: la base del buscador (24.063 perfumes) es una copia de Fragrantica que TERMINA EN 2024. Lo que salió
# en 2025-2026 no está (el 30-nov, 94 perfumes de la lista del dueño no existían en ella).
#
# Cómo funciona (la página es fija en GitHub y el teléfono no puede leer otras tiendas: el navegador se lo prohíbe):
#   1. El teléfono (pedidos.html o «+ Agregar» de precios.html) anota la búsqueda en busquedas.json del repositorio
#      PRIVADO de pedidos, con estado «pendiente».
#   2. ESTA computadora (buscar_internet.sh, que lanza reconstruir.sh cada 5 min y se queda vigilando ~4,5 min) la ve y busca:
#        · la ficha (marca, año, género, notas, acordes, foto) en Fragrantica, encontrando la página con Bing;
#        · el precio y el enlace en Liverpool y en Amazon México (las dos tiendas que dejan consultar; medido 1-dic:
#          Mercado Libre y Google piden comprobar que no es un robot, y Walmart, Sam's, Coppel, Sanborns, Suburbia,
#          Sears y Palacio bloquean desde el 29-nov). Para esas, la página da enlaces que el dueño abre con un toque.
#        · el precio sugerido con la regla de la tienda (datos/calcular_precios.py) sobre el de Liverpool (el más cercano
#          a 100 ml); si Liverpool no lo tiene, sobre Amazon, y se marca «solo Amazon».
#   3. Escribe el resultado en la misma búsqueda (estado «lista») y el teléfono lo muestra.
# Nada de esto toca la tienda pública: lo que el dueño decide agregar lo guarda la página (precios.csv y
# datos/extra_internet.json) y lo publica reconstruir.sh como cualquier agregado.
#
# Uso a mano:  python -I datos/buscar_internet.py               (atiende lo pendiente y vigila ~4,5 min)
#              python -I datos/buscar_internet.py --una         (atiende lo pendiente una vez y sale)
#              python -I datos/buscar_internet.py --probar "khamrah dukhan"   (busca e imprime, sin GitHub)
import base64, gzip, html, json, re, subprocess, sys, tempfile, time, unicodedata, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import precio_tienda as L      # noqa: E402  L.pedir (petición simple con reintentos), L.json_tras, L._ficha (Liverpool)
import calcular_precios as CP  # noqa: E402  CP.precios(referencia) → (con caja, sin caja, %, %): la regla vigente
from fotos_pedidos import gh, palabras, REPO, RAMA   # noqa: E402  mismo repositorio privado y misma sesión de GitHub
import presentar as P          # noqa: E402  notas en español, familia, épocas, concentración y descripción (= catálogo)

ARCHIVO = 'busquedas.json'
POR_VUELTA = 2          # búsquedas por mirada: cada una tarda ~5-10 s (medido 1-dic, tiendas a la vez)
GUARDAR = 40            # búsquedas que se conservan en el archivo (las más nuevas)
VIGILAR = 270           # s que cada vuelta se queda mirando si hay búsquedas nuevas (reconstruir.sh la relanza cada 5 min)
ESPERA = 3              # s entre una mirada y la siguiente (1-dic: antes 8; cada mirada sin cambios no gasta cupo, ver atender)
UA = L.UA


def pedir(url, idioma='es-MX,es;q=0.9'):
    req = L.urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': idioma})
    with L.urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def parecido(texto, titulo):
    """Cuántas palabras del texto buscado aparecen en el título (sin las vacías: eau, parfum, ml…). Una palabra cuenta
    si es el principio de la otra con 5 letras o más («chocolat» = «chocolate»)."""
    b, t = set(palabras(texto)), set(palabras(titulo))
    igual = lambda w: w in t or (len(w) >= 5 and any(x.startswith(w) or (len(x) >= 5 and w.startswith(x)) for x in t))
    return sum(1 for w in b if igual(w)), len(b)


def ml_de(titulo):
    """Mililitros escritos en el título; las onzas se pasan a ml (3.4 oz = 100 ml, como se venden)."""
    m = re.search(r'(\d{1,3}(?:[.,]\d+)?)\s*(?:ml|mL|ML|Ml)\b', titulo or '')
    if m: return int(round(float(m.group(1).replace(',', '.'))))
    m = re.search(r'(\d{1,2}(?:[.,]\d+)?)\s*(?:fl\.?\s*)?(?:oz|onzas?|ounces?)\b', titulo or '', re.I)
    if m: return int(round(float(m.group(1).replace(',', '.')) * 29.5735 / 5) * 5)
    return None


# Lo que no es el frasco solo: no sirve de referencia de precio si hay otra oferta (Armaf 1-dic: el sugerido salía del kit).
NO_FRASCO = re.compile(r'\b(kit|set|estuche|coffret|muestras?|sample|body|lotion|desodorante|deo|mini|travel|decant|tester)\b', re.I)


# ---------------------------------------------------------------- Fragrantica (la ficha)
MARCAS_VISTAS = set()
CACHE_MARCAS = AQUI / 'cache_fragrantica'          # en .gitignore: si no, reconstruir.sh vería la carpeta «sin publicar»
GENERICAS = {'perfumes', 'parfums', 'fragrances', 'fragrance', 'profumi', 'perfumery', 'paris', 'london', 'cosmetics',
             'beauty', 'collection', 'maison'}
_marcas = None


def cubre(buscadas, candidato):
    """Cuántas palabras buscadas están en el candidato: igual, empezando igual (5 letras o más: «chocolat» =
    «chocolate») o pegadas («9pm» = «9 PM»)."""
    c = palabras(candidato)
    pegado = ''.join(re.sub(r'[^a-z0-9]', '', w) for w in re.sub(r'[^a-z0-9 ]', ' ', candidato.lower()).split())
    igual = lambda w: w in c or (len(w) >= 5 and any(x.startswith(w) or (len(x) >= 5 and w.startswith(x)) for x in c)) \
        or (len(w) >= 3 and w in pegado)
    return sum(1 for w in buscadas if igual(w)), len(c)


def _cargar_marcas():
    global _marcas
    if _marcas is None:
        with gzip.open(AQUI / 'todos.json.gz', 'rt', encoding='utf-8') as fh:
            _marcas = sorted({x['marca_slug'] for x in json.load(fh)})
    return _marcas


def lista_marca(slug):
    """Todos los perfumes de una marca en Fragrantica [(marca, nombre, fid)], o None si no es una marca de Fragrantica.
    Se guarda 7 días en cache_fragrantica/ para no volver a pedir 1-3 MB."""
    CACHE_MARCAS.mkdir(exist_ok=True)
    arch = CACHE_MARCAS / (re.sub(r'[^a-z0-9-]', '_', slug)[:80] + '.json')
    if arch.exists() and time.time() - arch.stat().st_mtime < 7 * 86400:
        return json.loads(arch.read_text(encoding='utf-8'))
    try: t = pedir(f'https://www.fragrantica.com/designers/{slug}.html', 'en-US,en;q=0.9')
    except Exception: return None                         # 404: no es una marca de Fragrantica
    lista = sorted({(m, n, i) for m, n, i in re.findall(r'/perfume/([^/"]+)/([^/"]+)-(\d+)\.html', t) if m.lower() == slug})
    arch.write_text(json.dumps(lista), encoding='utf-8')
    return lista


def marcas_en(texto):
    """Marcas de Fragrantica escritas en el texto, la más larga primero («maison-alhambra» antes que «alhambra»).
    Una palabra de la marca cuenta si está tal cual en el texto (1-dic: «Bond No 9» no se reconocía porque «9», de una
    sola letra, se quitaba antes de comparar), empieza igual (5 letras o más) o va pegada («9pm»)."""
    crudas = set(re.sub(r'[^a-z0-9 ]', ' ', texto.lower()).split())
    pal = set(palabras(texto))
    pegado = re.sub(r'[^a-z0-9]', '', texto.lower())
    esta = lambda w: w in crudas or w in pal or (len(w) >= 3 and w in pegado) or \
        (len(w) >= 5 and any(x.startswith(w) or (len(x) >= 5 and w.startswith(x)) for x in pal))
    esenciales = lambda s: [w for w in s.split('-') if w not in GENERICAS] or s.split('-')
    cands = [s for s in _cargar_marcas() if all(esta(w) for w in esenciales(s))]
    cands.sort(key=lambda s: -len(esenciales(s)))
    return cands


def por_marca(texto, pistas=()):
    """Segundo camino a la ficha cuando Bing no la da (1-dic: 3 de 10 perfumes probados, entre ellos «Armaf Odyssey
    Dubai Chocolat» y «Afnan 9pm Rebel»). Fragrantica tiene una página por marca con TODOS sus perfumes (Armaf 440,
    Afnan 175): se reconoce la marca en el texto, se abre esa página y se elige el perfume que tiene todas las palabras
    buscadas y menos palabras de sobra («Odyssey Dubai Chocolat» antes que «… Body Mist»)."""
    tw = palabras(texto)
    cands = marcas_en(texto)
    cands += [s for s in pistas if s not in cands]
    crudas = re.sub(r'[^a-z0-9 ]', ' ', texto.lower()).split()
    cands += [s for s in ('-'.join(crudas[:k]) for k in (2, 1)) if s and s not in cands]   # marcas que la base no tiene
    for slug in cands[:4]:
        lista = lista_marca(slug)
        if not lista: continue
        de_marca = set(slug.split('-'))
        resto = [w for w in tw if w not in de_marca and not cubre([w], slug.replace('-', ' '))[0]] or tw
        mejores = []
        for m, n, i in lista:
            p, total = cubre(resto, n.replace('-', ' '))
            if p == len(resto):
                mejores.append((total - p, len(n.split('-')), i, f'https://www.fragrantica.com/perfume/{m}/{n}-{i}.html'))
        if mejores:
            mejores.sort()
            return [(i, u) for _, _, i, u in mejores[:3]]   # empate: el nombre más corto («Sauvage» antes que «Eau Sauvage»)
    return []


def _esta(w, texto_crudo, texto_palabras):
    """¿La palabra w (de un nombre de Fragrantica) está en el título de una tienda? Igual, o empezando igual con 5 letras
    o más; pegada solo si lleva números («9pm» = «9 PM»). Más estricto que cubre(): aquí el texto es largo (título de
    tienda) y una palabra corta pegada daría falsos aciertos («man» dentro de «romance»)."""
    if w in texto_palabras: return True
    if len(w) >= 5 and any(x.startswith(w) or (len(x) >= 5 and w.startswith(x)) for x in texto_palabras): return True
    return bool(re.search(r'\d', w)) and w in texto_crudo.replace(' ', '')


def ficha_de_titulo(titulo):
    """Producto de tienda → su ficha de Fragrantica (1-dic, dueño: «hice una búsqueda y me aparecieron los links, necesito
    un botón para agregar ese producto… con imágenes, nombre completo»). Sin ficha no hay foto, notas ni nombre limpio.
    Cómo: se reconoce la marca en el título, se abre su lista de perfumes en Fragrantica y se elige el perfume cuyo
    nombre está ENTERO dentro del título; si varios, el de más palabras («Sauvage Elixir» antes que «Sauvage») y la
    misma concentración. El nombre que se guarda es el de Fragrantica: sin «100 ml», «para hombre», «estuche»…"""
    crudo = re.sub(r'[^a-z0-9 ]', ' ', unicodedata.normalize('NFD', titulo.lower()).encode('ascii', 'ignore').decode())
    tp = set(palabras(titulo))
    conc = P.concentracion_de(titulo)
    for slug in marcas_en(titulo)[:3]:
        lista = lista_marca(slug)
        if not lista: continue
        de_marca = set(slug.split('-'))
        mejores = []
        for m, n, i in lista:
            nw = [w for w in palabras(n.replace('-', ' ')) if w not in de_marca]
            if nw and all(_esta(w, crudo, tp) for w in nw):
                # Concentración: la misma del título primero; después el nombre que no dice ninguna (el original:
                # «Sauvage» es el EDT); al final el que dice OTRA («Sauvage Eau de Parfum» para un título EDT).
                c = P.concentracion_de(n.replace('-', ' '))
                orden_c = 0 if c == conc else 1 if c is None else 2
                # A igual número de palabras, las más largas ganan (1-dic: «New York Lafayette Street» salía como
                # «Eau de New York» y no como «Lafayette Street»: «new york» y «lafayette street» son 2 palabras cada uno).
                mejores.append((-len(nw), -sum(map(len, nw)), orden_c, len(n), i,
                                f'https://www.fragrantica.com/perfume/{m}/{n}-{i}.html'))
        if mejores:
            mejores.sort()
            return mejores[0][4], mejores[0][5]
    return None


def enlaces_bing(texto):
    """Páginas de perfume de Fragrantica que Bing da para el texto. Los enlaces de Bing vienen envueltos
    (bing.com/ck/a?…&u=a1<base64>): se desenvuelven. Medido 1-dic: encuentra 2 de 4 perfumes de 2025 probados;
    si no encuentra, la búsqueda sigue con las tiendas."""
    t = pedir('https://www.bing.com/search?q=' + urllib.parse.quote_plus('site:fragrantica.com ' + texto), 'en-US,en;q=0.9')
    out = []
    for u in re.findall(r'href="(https://www\.bing\.com/ck/a\?[^"]+)"', t):
        m = re.search(r'[?&;]u=a1([A-Za-z0-9_\-]+)', html.unescape(u))
        if m:
            s = m.group(1) + '=' * (-len(m.group(1)) % 4)
            try: out.append(base64.urlsafe_b64decode(s).decode())
            except Exception: pass
    out += re.findall(r'href="(https?://www\.fragrantica\.[a-z.]+/perfume/[^"]+)"', t)
    # Bing a veces ignora «site:» y da la página de la MARCA en Fragrantica (Rasasi, 1-dic): se guarda para por_marca().
    for x in out:
        m = re.search(r'fragrantica\.[a-z.]+/(?:designers|disenador|designer)/([^/?#"]+)\.html', x)
        if m: MARCAS_VISTAS.add(m.group(1).lower())
    fids = {}
    for x in out:
        m = re.search(r'fragrantica\.[a-z.]+/perfume/([^/]+)/([^/?#]+)-(\d+)\.html', x)
        if m and m.group(3) not in fids:
            fids[m.group(3)] = f'https://www.fragrantica.com/perfume/{m.group(1)}/{m.group(2)}-{m.group(3)}.html'
    return list(fids.items())


def ficha_fragrantica(fid, url):
    t = pedir(url, 'en-US,en;q=0.9')
    tit = html.unescape(re.search(r'<title>([^<]+)', t).group(1)) if '<title>' in t else ''
    # «Khamrah Dukhan Lattafa Perfumes cologne - a new fragrance for men 2025»
    nombre_marca = re.search(r'itemprop="name"[^>]*>\s*([^<]+?)\s*<', t)
    marca = re.search(r'itemprop="brand"[^>]*>.*?itemprop="name"[^>]*>\s*([^<]+?)\s*<', t, re.S)
    slug_marca, slug_nombre = re.search(r'/perfume/([^/]+)/(.+)-\d+\.html', url).groups()
    marca = html.unescape(marca.group(1)) if marca else slug_marca.replace('-', ' ')
    nombre = html.unescape(nombre_marca.group(1)) if nombre_marca else slug_nombre.replace('-', ' ')
    if nombre.lower().endswith(' ' + marca.lower()): nombre = nombre[: -len(marca) - 1].strip()
    gen = 'unisex' if 'women and men' in tit else 'hombre' if 'for men' in tit else 'mujer' if 'for women' in tit else 'unisex'
    anio = re.search(r'(19|20)\d\d\s*$', tit.strip())

    def nivel(n):
        i = t.find(f'notes="{n}"')
        if i < 0: return []
        j = t.find('</pyramid-level-new>', i)
        return [html.unescape(a).strip().lower() for a in re.findall(r'alt="([^"]+)"', t[i:j if j > 0 else i + 20000])]
    i = t.lower().find('main accords')
    acordes = [html.unescape(a).strip().lower() for a in re.findall(r'<span class="truncate">([^<]+)</span>', t[i:i + 8000])][:8] if i >= 0 else []
    votos = re.search(r'itemprop="ratingCount" content="(\d+)"', t)
    nota = re.search(r'itemprop="ratingValue"[^>]*>([\d.]+)<', t)
    salida, corazon, fondo = nivel('top'), nivel('middle'), nivel('base')
    if not (salida or corazon or fondo):   # perfumes con una sola lista de notas, sin pirámide
        salida = nivel('none') or nivel('all')
    return {'fid': int(fid), 'marca_slug': slug_marca.lower(), 'nombre_slug': slug_nombre.lower(), 'marca': marca,
            'nombre': nombre, 'genero': gen, 'anio': int(anio.group(0)) if anio else None, 'acordes': acordes,
            'salida': salida, 'corazon': corazon, 'fondo': fondo, 'votos': int(votos.group(1)) if votos else 0,
            'nota': float(nota.group(1)) if nota else None, 'fuente': url,
            'foto': f'https://fimgs.net/mdimg/perfume/375x500.{fid}.jpg'}


# ---------------------------------------------------------------- tiendas (precio y dónde)
def liverpool(texto, cuantos=3):
    t = pedir('https://www.liverpool.com.mx/tienda?s=' + urllib.parse.quote_plus(texto)).replace('\\"', '"')
    regs = L.json_tras(t, '"records":') or []
    cands = []
    for r in regs:
        tit = r.get('title') or ''
        p, n = parecido(texto, tit + ' ' + (r.get('brand') or ''))
        if n and p * 2 >= n: cands.append((p, r))
    cands.sort(key=lambda x: -x[0])
    out = []
    def leer(pr):
        try: return L._ficha(pr[1]['productId'])
        except Exception: return None
    # Las páginas de producto a la vez (1-dic: de una en una eran ~8 s de los ~20 de una búsqueda).
    with ThreadPoolExecutor(3) as ex: hojas = list(ex.map(leer, cands[:cuantos]))
    for (p, r), f in zip(cands[:cuantos], hojas):
        if not f: continue
        for v in f.get('variantes', []):
            pr = v.get('antes')
            if not pr: continue
            ml = ml_de(str(v.get('ml') or '')) or ml_de(str(v.get('ml') or '') + ' ml') or ml_de(r.get('title'))
            o = {'tienda': 'Liverpool', 'titulo': f"{r.get('brand') or ''} {r.get('title') or ''}".strip(),
                 'ml': ml, 'precio': float(pr), 'enlace': f"https://www.liverpool.com.mx/tienda/pdp/x/{r['productId']}",
                 'vendedor': (f.get('ofertas') or [{}])[0].get('vendedor'), 'coincide': p}
            if not any((x['titulo'], x['ml'], x['precio']) == (o['titulo'], o['ml'], o['precio']) for x in out): out.append(o)
    return out


def amazon(texto, cuantos=6):
    t = pedir('https://www.amazon.com.mx/s?k=' + urllib.parse.quote_plus(texto + ' perfume'))
    if 'captcha' in t.lower(): raise RuntimeError('Amazon pide comprobar que no es un robot')
    if len(t) < 50000 and 's-search-result' not in t: raise RuntimeError('Amazon dijo «vas muy rápido»')
    out = []
    for b in re.split(r'(?=<div[^>]*data-asin="[A-Z0-9]{10}"[^>]*data-component-type="s-search-result")', t)[1:]:
        asin = re.search(r'data-asin="([A-Z0-9]{10})"', b)
        tit = re.search(r'<h2[^>]*aria-label="([^"]+)"', b) or re.search(r'<h2[^>]*>.*?<span[^>]*>([^<]+)</span>', b, re.S)
        precios = [x for x in re.findall(r'class="a-offscreen">([^<]+)<', b) if 'lista' not in x.lower()]
        foto = re.search(r'<img[^>]*class="s-image"[^>]*\ssrc="([^"]+)"', b)
        if not (asin and tit and precios): continue
        try: pr = float(precios[0].replace('$', '').replace(',', '').strip())
        except ValueError: continue
        titulo = re.sub(r'^\s*Anuncio patrocinado:\s*', '', html.unescape(tit.group(1))).strip()   # 1-dic: venía pegado al nombre
        p, n = parecido(texto, titulo)
        if not n or p * 2 < n: continue
        out.append({'tienda': 'Amazon México', 'titulo': titulo, 'ml': ml_de(titulo), 'precio': pr, 'coincide': p,
                    'enlace': f'https://www.amazon.com.mx/dp/{asin.group(1)}', 'foto': foto.group(1) if foto else None})
    out.sort(key=lambda x: -x['coincide'])
    return out[:cuantos]


SEPHORA = 'https://www.sephora.com.mx'
# Palabras que no distinguen una marca de Sephora («jo-malone-london» = Jo Malone) y nombres que la gente escribe
# distinto del de Sephora (la página corta los acentos: Lancôme → «lanc»).
SEPH_GENERICAS = {'london', 'paris', 'perfumes', 'fragrances', 'beauty', 'cosmetics', 'collection', '1'}
SEPH_ALIAS = {'lancome': 'lanc', 'armani': 'giorgio-armani', 'dolce': 'dolceandgabbana', 'gabbana': 'dolceandgabbana',
              'zadig': 'zadigandvoltaire', 'ysl': 'yves-saint-laurent', 'boss': 'hugo-boss', 'kiehls': 'kiehl',
              'paco': 'rabanne', 'gaultier': 'jean-paul-gaultier', 'kilian': 'kilian-paris', 'jacobs': 'marc-jacobs-perfumes'}
ES_FRAGANCIA = re.compile(r'eau de|parfum|perfume|cologne|colonia|elixir|extrait|toilette|fragancia|\bedp\b|\bedt\b', re.I)


def _cache(nombre, dias, traer):
    """Lo leído de Sephora se guarda en cache_fragrantica/ (ignorada por git): la lista de marcas 7 días, los productos
    de una marca 1 día (los precios cambian poco y la página de una marca pesa 1-2 MB)."""
    CACHE_MARCAS.mkdir(exist_ok=True)
    arch = CACHE_MARCAS / nombre
    if arch.exists() and time.time() - arch.stat().st_mtime < dias * 86400:
        return json.loads(arch.read_text(encoding='utf-8'))
    v = traer()
    arch.write_text(json.dumps(v, ensure_ascii=False), encoding='utf-8')
    return v


def sephora(texto, pistas=(), cuantos=3):
    """Sephora México (1-dic, pedido del dueño: «una tienda física tiene más peso» que Amazon). Medido 1-dic: es la
    ÚNICA de las tiendas que nombró que se deja leer (Coppel 403, Suburbia manda a iniciar sesión, Bodega Aurrera y
    Sam's devuelven una página de bloqueo, Costco necesita un navegador completo, Soriana no tiene búsqueda legible).
    Su buscador no trae productos legibles, pero la página de cada MARCA sí (hasta 300 productos con nombre y precio).
    Solo tiene 127 marcas, casi todas de diseñador (Dior, Carolina Herrera, YSL, Valentino…): ninguna árabe.
    Cómo: se reconoce la marca (en el texto o en las pistas: marca de la ficha y de Liverpool), se leen sus productos,
    se eligen los perfumes con las palabras buscadas y se abre la página de los mejores para el precio de CADA tamaño
    (el de la lista es el del tamaño más chico: Born in Roma 930 = 10 ml; 100 ml = 4.100)."""
    marcas = _cache('_sephora_marcas.json', 7, lambda: sorted(
        {s for s in re.findall(r'categories/marcas/([a-z0-9-]+)', pedir(SEPHORA + '/categories/marcas/')) if len(s) >= 3}))
    crudas = lambda s: re.sub(r'[^a-z0-9 ]', ' ', s.lower()).split()
    esenciales = lambda s: [w for w in s.split('-') if w not in SEPH_GENERICAS] or s.split('-')
    elegidas = []
    for fuente in list(pistas) + [texto]:                 # primero la marca de la ficha y de Liverpool, después el texto
        ws = crudas(fuente)
        for s in [SEPH_ALIAS[w] for w in ws if w in SEPH_ALIAS] + [s for s in marcas if all(w in ws for w in esenciales(s))]:
            if s in marcas and s not in elegidas: elegidas.append(s)
    out = []
    for slug in elegidas[:2]:
        def traer():
            t = pedir(f'{SEPHORA}/categories/marcas/{slug}?listview=true&sz=300&start=0')
            vistos = {}
            for ch in t.split('data-cnstrc-item-id="')[1:]:
                pid = ch[:ch.find('"')]
                nm = re.search(r'data-cnstrc-item-name="([^"]+)"', ch[:400])
                br = re.search(r'data-brand="([^"]*)"', ch)
                if nm and pid.isdigit() and pid not in vistos:
                    vistos[pid] = [pid, html.unescape(nm.group(1)), html.unescape(br.group(1)) if br else '']
            return list(vistos.values())
        prods = _cache(f'sephora_{slug}.json', 1, traer)
        # Las 3 primeras fichas de CADA página de marca son de otras marcas (un carrusel de anuncios): se queda la marca
        # que más se repite en la página, que es la de la página.
        from collections import Counter
        dueña = Counter(b for _, _, b in prods).most_common(1)
        prods = [x for x in prods if dueña and x[2] == dueña[0][0]]
        de_marca = set(crudas(slug.replace('-', ' ')) + crudas(dueña[0][0] if dueña else ''))
        resto = [w for w in palabras(texto) if w not in de_marca] or palabras(texto)
        total = len(set(palabras(texto)))
        cands = []
        for pid, nombre, marca in prods:
            if not ES_FRAGANCIA.search(nombre) or NO_FRASCO.search(nombre): continue
            p, n = parecido(texto, nombre + ' ' + marca)
            if not n or p * 2 < n: continue
            cubiertas, largo = cubre(resto, nombre)
            cands.append((-p, -cubiertas, largo - cubiertas, pid, nombre, marca, p))
        cands.sort()
        def hoja(c):
            try: return pedir(f'{SEPHORA}/products-{c[3]}.html')
            except Exception: return None
        with ThreadPoolExecutor(3) as ex: hojas = list(ex.map(hoja, cands[:cuantos]))   # a la vez (1-dic: rapidez)
        for (_, _, sobra, pid, nombre, marca, p), t in zip(cands[:cuantos], hojas):
            if not t: continue
            tam = {a: re.sub(r'\s+', ' ', b).strip() for a, b in
                   re.findall(r'data-pid="(\d+)"[^>]*>\s*([^<]{1,30}?)\s*</option>', t)}
            precios = []
            for ch in t.split('data-carouselpid="')[1:]:
                pr = re.search(r'itemprop="price" content="([\d.]+)"', ch[:1500])
                # El tamaño: en la lista desplegable (varios tamaños) o al final del nombre («… BY DIOR - 100 ML»).
                nm = re.search(r'itemprop="name" content="[^"]*?-\s*([\d.,]+\s*ML)"', ch[:1500], re.I)
                medida = tam.get(ch[:ch.find('"')]) or (nm.group(1) if nm else '')
                agotado = 'OutOfStock' in ch[:1500]
                if pr: precios.append((medida + (' (agotado)' if agotado else ''), float(pr.group(1))))
            if not precios:                                # producto de un solo tamaño
                pr = re.search(r'itemprop="price" content="([\d.]+)"', t)
                d = re.search(r'"dimension":"([^"]*)"', t)
                if pr: precios.append((d.group(1) if d else '', float(pr.group(1))))
            for medida, precio in precios:
                pre = '' if nombre.lower().startswith(marca.lower()) else marca.title() + ' '   # «Valentino Valentino Born…»
                o = {'tienda': 'Sephora México', 'titulo': f'{pre}{nombre.title()} {medida}'.strip(),
                     'ml': ml_de(medida), 'precio': precio, 'coincide': p, 'sobra': sobra,
                     'enlace': f'{SEPHORA}/products-{pid}.html'}
                if precio > 0 and not any((x['titulo'], x['precio']) == (o['titulo'], o['precio']) for x in out):
                    out.append(o)
        if out: break
    return out


def precios_propios(ruta_csv=AQUI.parent / 'precios.csv'):
    """Lo que la TIENDA ya sabe del precio, con la misma cuenta que el catálogo (armar_catalogo.precio_buscador):
    su precio en precios.csv, la lista de 131 marcas del dueño y el estimado por su marca."""
    import csv
    from fractions import Fraction
    en_tienda, lista = {}, {}
    if ruta_csv.exists():
        for r in csv.DictReader(ruta_csv.read_text(encoding='utf-8-sig').splitlines()):
            try: en_tienda[int(str(r.get('id', '')).strip())] = (int(float(r['sin caja'])), int(float(r['con caja'])))
            except (ValueError, KeyError, TypeError): pass
    arch = AQUI / 'precio_lista_131_marcas.csv'
    if CP.USAR_LISTA_131 and arch.exists():
        for r in csv.DictReader(arch.read_text(encoding='utf-8-sig').splitlines()):
            try: lista[int(r['id'].strip())] = (int(round(float(r['precio']))), (r.get('tienda') or '').strip(), r['tipo'].strip())
            except (ValueError, KeyError): pass
    estimar = CP.estimador_por_marca(ruta_csv)[0] if ruta_csv.exists() else None
    desconocida = estimar('\x00 marca que no existe') if estimar else None
    return {'en_tienda': en_tienda, 'lista': lista, 'estimar': estimar, 'desconocida': desconocida, 'Fraction': Fraction}


FISICAS = ('Liverpool', 'Sephora México')


def _elegir(ofertas, tienda, total, exacto, conc=None):
    cand = [o for o in ofertas if o['tienda'] == tienda and o.get('precio')]
    if not cand: return None
    mejor = max(o.get('coincide', 0) for o in cand)
    if exacto and mejor < total: return None
    cand = [o for o in cand if o.get('coincide', 0) == mejor]
    cand = [o for o in cand if not NO_FRASCO.search(o['titulo'])] or cand
    if conc:   # la ficha dice la concentración (Sauvage Eau de Parfum): el precio de ESA, no el del Parfum ni el del EDT
        cand = [o for o in cand if P.concentracion_de(o['titulo']) == conc] or cand
    return min(cand, key=lambda o: (o.get('sobra', 0), abs((o.get('ml') or 100) - 100)))


def sugerido(ofertas, texto, ficha=None, propios=None):
    """El precio sugerido, en este orden (1-dic, dueño: «amazon no es fiable como fuente de información, una tienda física
    tiene más peso»; y la regla del catálogo del 29-nov: sin Liverpool → lista del dueño → estimado por marca):
      1. el precio que la tienda YA tiene para ese perfume (precios.csv) — si ya lo vende, no se inventa otro;
      2. Liverpool con todas las palabras buscadas;   3. Sephora México con todas;
      4. la lista de 131 marcas del dueño (precio de otras tiendas que él juntó);
      5. el estimado por su marca (promedio de lo que la tienda cobra de esa marca), solo si la marca ya tiene precios;
      6. Amazon con todas las palabras (se avisa: poco fiable);   7. tienda física parecida;   8. Amazon parecido.
    Dentro de una tienda manda el parecido; a igual parecido, el frasco solo gana al kit (Armaf 1-dic: quitar el kit
    primero hacía saltar a OTRO perfume), la concentración de la ficha, menos palabras de sobra y el tamaño más cercano
    a 100 ml. Liverpool cobra el estuche como el frasco (mediana 1,00, 29-nov)."""
    total = len(set(palabras(texto)))
    conc = P.concentracion_de(ficha['nombre']) if ficha else None
    fid = ficha.get('fid') if ficha else None
    pr = propios or {}

    def con_regla(ref, de, aviso=None, o=None, exacto=True):
        con, sin, _, _ = CP.precios(pr['Fraction'](int(round(ref))) if pr.get('Fraction') else int(round(ref)))
        r = {'con': int(con), 'sin': int(sin), 'referencia': int(round(ref)), 'de': de, 'exacto': exacto, 'aviso': aviso}
        if o: r.update({'ml': o.get('ml'), 'titulo': o['titulo'], 'enlace': o['enlace'], 'kit': bool(NO_FRASCO.search(o['titulo']))})
        return r

    if fid and fid in pr.get('en_tienda', {}):
        sin, con = pr['en_tienda'][fid]
        # Además, lo que daría la regla con el mercado de hoy, para ver si el precio guardado quedó viejo.
        mercado = sugerido(ofertas, texto, ficha, {**pr, 'en_tienda': {}})
        return {'con': con, 'sin': sin, 'referencia': None, 'de': 'tu lista de precios', 'exacto': True,
                'aviso': 'ya lo tienes con precio en tu lista: es el tuyo, no se recalculó', 'mercado': mercado}
    for tienda in FISICAS:
        o = _elegir(ofertas, tienda, total, True, conc)
        if o: return con_regla(o['precio'], tienda, None, o)
    if fid and fid in pr.get('lista', {}):
        ref, tienda, tipo = pr['lista'][fid]
        return con_regla(ref, f'tu lista de marcas ({tienda or "otras tiendas"})',
                         None if tipo == 'real' else 'ese precio de tu lista es aproximado')
    if ficha and pr.get('estimar'):
        ref = pr['estimar'](ficha['marca'])
        if ref != pr['desconocida']:
            return con_regla(ref, f'el promedio de {ficha["marca"]} en tu tienda',
                             'ninguna tienda física lo tiene con ese nombre: es un estimado por su marca')
    o = _elegir(ofertas, 'Amazon México', total, True, conc)
    if o: return con_regla(o['precio'], 'Amazon México',
                           'ninguna tienda física lo tiene: se usó Amazon, que no es fuente fiable (suele ser más barato o de importación)', o)
    for tienda in FISICAS + ('Amazon México',):
        o = _elegir(ofertas, tienda, total, False, conc)
        if o: return con_regla(o['precio'], tienda, None, o, exacto=False)
    return None


VARIOS = re.compile(r'gift|piece|piezas|collection|colecci[oó]n|\d\s*[x×]\s*\d', re.I)
# En la base, los perfumes sin nombre bonito traen el de la dirección web («bond-no-9», «the-scent-of-peace», «dior»).
bonito = lambda t: t.replace('-', ' ').title() if t and t == t.lower() else t


def _ficha_o_base(fid, url, base_fids, arabes):
    if base_fids and int(fid) in base_fids:
        b = dict(base_fids[int(fid)])
        b['marca'], b['nombre'] = bonito(b.get('marca')), bonito(b.get('nombre'))
        return {'fid': int(fid), 'ya_en_base': True, 'fuente': url,
                'foto': f'https://fimgs.net/mdimg/perfume/375x500.{fid}.jpg', **b}
    f = ficha_fragrantica(fid, url)
    f['arabe'] = bool(arabes and f['marca_slug'] in arabes)
    return f


def sugerido_de(f, ofertas, propios):
    """Precio sugerido de UNA ficha con los productos de tienda que son ese perfume (los que se reconocieron como otro
    perfume no cuentan: 1-dic, que «Sauvage Elixir» no ponga precio a «Sauvage»)."""
    t2 = f"{f.get('marca') or ''} {f.get('nombre') or ''}"
    ofs = [{**o, 'coincide': parecido(t2, o['titulo'])[0]} for o in ofertas if o.get('fid') in (None, f['fid'])]
    return sugerido(ofs, t2, f, propios)


# Cuántas fichas nuevas salen de productos de tienda. 1-dic: con 3, «Blonde no 9» dejó sin botón 5 perfumes de Bond
# No. 9 de Amazon que sí se habían reconocido. Las que ya están en la base no cuestan nada; las otras, una lectura
# de Fragrantica cada una (4 a la vez).
MAX_DE_OFERTAS = 8


def de_ofertas(res, base_fids, arabes, entero):
    """Cada producto de tienda → su ficha de Fragrantica (ficha_de_titulo). Marca o['fid'] en el producto y agrega a
    res['fichas'] hasta MAX_DE_OFERTAS fichas nuevas con «de_oferta» (de qué producto salió), para que el dueño las agregue con su
    botón aunque lo que escribió no se pareciera («Blonde no 9» → Bond No. 9 de Liverpool)."""
    # Los sets y colecciones no son un perfume: su título nombra varios y daría una ficha cualquiera (1-dic: «My Yara
    # Collection 4×25 ml» salía como «Yara Moi»).
    orden = sorted([o for o in res['ofertas'] if not (NO_FRASCO.search(o['titulo']) or VARIOS.search(o['titulo']))],
                   key=lambda o: (o['tienda'] not in FISICAS, -o.get('coincide', 0)))[:16]
    # Mismo producto en otro tamaño = misma ficha. La clave guarda «eau de toilette» / «parfum» (palabras() los quita y
    # el EDT de Sauvage salía con la ficha del EDP, 1-dic); solo se quitan números y unidades.
    clave = lambda o: ' '.join(w for w in re.sub(r'[^a-z ]', ' ', o['titulo'].lower()).split() if w not in ('ml', 'oz'))
    # Las listas de marca que faltan, a la vez (cada una 1-3 MB; después quedan 7 días guardadas).
    slugs = list(dict.fromkeys(s for o in orden for s in marcas_en(o['titulo'])[:1]))
    with ThreadPoolExecutor(3) as ex: list(ex.map(lista_marca, slugs[:4]))
    vistas = {f['fid'] for f in res['fichas']}
    hechos, nuevas = {}, {}
    for o in orden:
        k = clave(o)
        if k not in hechos:
            r = ficha_de_titulo(o['titulo'])
            hechos[k] = (int(r[0]), r[1]) if r else None
        if not hechos[k]: continue
        fid, url = hechos[k]
        o['fid'] = fid
        if fid not in vistas and fid not in nuevas and len(nuevas) < MAX_DE_OFERTAS: nuevas[fid] = (url, o)

    def traer(x):
        fid, (url, o) = x
        try: f = _ficha_o_base(fid, url, base_fids, arabes)
        except Exception as e: return f'Fragrantica no respondió para {url}: {str(e)[:80]}'
        f['de_oferta'] = {'tienda': o['tienda'], 'titulo': o['titulo'], 'enlace': o['enlace']}
        f['exacto'] = bool(entero(url))
        if not f.get('ya_en_base'): f.update(como_catalogo(f))
        return f
    with ThreadPoolExecutor(4) as ex:
        for f in ex.map(traer, nuevas.items()):
            if isinstance(f, str): res['avisos'].append(f)
            else: res['fichas'].append(f)
    # Los productos que no se reconocieron siguen igual (sin botón): se cuentan para medir cuánto pasa.
    res['sin_ficha'] = sum(1 for o in res['ofertas'] if not o.get('fid'))


def buscar(texto, base_fids=None, arabes=None, propios=None):
    """Busca la ficha y los precios. 1-dic (dueño: «¿puedes hacer más rápida la búsqueda?»): las tiendas, Bing, las
    fichas y Sephora van A LA VEZ, no en fila con pausas (antes 14-21 s, la mitad esperando)."""
    res = {'fichas': [], 'ofertas': [], 'avisos': []}
    tw = set(palabras(texto))
    parte = lambda u: re.sub(r'[-/]', ' ', u.split('/perfume/')[1])
    entero = lambda u: bool(tw) and cubre(list(tw), parte(u))[0] == len(tw)
    MARCAS_VISTAS.clear()
    _cargar_marcas()
    enl = []
    with ThreadPoolExecutor(3) as ex:
        tareas = [('Liverpool', ex.submit(liverpool, texto)), ('Amazon México', ex.submit(amazon, texto)),
                  ('Bing', ex.submit(enlaces_bing, texto))]
        for nombre, t in tareas:
            try:
                v = t.result()
                if nombre == 'Bing': enl = v
                else: res['ofertas'] += v
            except Exception as e:
                res['avisos'].append(f'{nombre} no respondió: {str(e)[:80]}')
    # Otras formas de pedirle a Bing la ficha, solo si la primera no la trajo. Bing cambia lo que devuelve (Khamrah
    # Dukhan, 1-dic: «Khamrah Dukhan» no trajo su ficha y «Lattafa Khamrah Dukhan» sí): si el texto no trae la marca,
    # se la toma de la primera palabra de un producto de tienda que coincide entero.
    formas = [texto + ' perfume notes']
    for o in res['ofertas']:
        primera = (palabras(o['titulo']) or [''])[0]
        if o.get('coincide', 0) >= len(tw) and primera and primera not in tw:
            formas.append(primera + ' ' + texto)
            break
    for q in formas:
        if any(entero(u) for _, u in enl): break
        time.sleep(1)
        try: enl += [x for x in enlaces_bing(q) if x[0] not in dict(enl)]
        except Exception as e: res['avisos'].append(f'Bing no respondió: {str(e)[:80]}')
    if not any(entero(u) for _, u in enl):
        try:
            # Pistas de marca: las páginas de marca que dio Bing y la marca de los productos de tienda que coinciden
            # enteros (el texto «Club de Nuit Intense Man» no dice «Armaf»; Liverpool sí).
            pistas = sorted(MARCAS_VISTAS)
            for o in res['ofertas']:
                if o.get('coincide', 0) >= len(tw):
                    w = re.sub(r'[^a-z0-9 ]', ' ', o['titulo'].lower()).split()
                    pistas += ['-'.join(w[:2]), w[0]] if w else []
            enl = [x for x in por_marca(texto, list(dict.fromkeys(pistas))) if x[0] not in dict(enl)] + enl
        except Exception as e:
            res['avisos'].append(f'Lista de la marca en Fragrantica no respondió: {str(e)[:80]}')
    enl.sort(key=lambda x: -cubre(list(tw), parte(x[1]))[0])      # orden estable: lo de por_marca queda delante
    # Sephora (su marca sale de la ficha o de Liverpool: Dior, Carolina Herrera…) a la vez que las fichas.
    pistas = [re.search(r'/perfume/([^/]+)/', u).group(1).replace('-', ' ') for _, u in enl if entero(u)][:1]
    pistas += [o['titulo'] for o in res['ofertas'] if o['tienda'] == 'Liverpool' and o.get('coincide', 0) >= len(tw)][:1]

    def traer(x):
        try: return _ficha_o_base(x[0], x[1], base_fids, arabes)
        except Exception as e: return f'Fragrantica no respondió para {x[1]}: {str(e)[:80]}'
    with ThreadPoolExecutor(4) as ex:
        seph = ex.submit(sephora, texto, pistas)
        for f in ex.map(traer, enl[:3]):
            if isinstance(f, str): res['avisos'].append(f)
            else: res['fichas'].append(f)
        try: res['ofertas'] += seph.result()
        except Exception as e: res['avisos'].append(f'Sephora no respondió: {str(e)[:80]}')
    for f in res['fichas']:
        f['exacto'] = bool(entero(f['fuente']))
        if f.get('ya_en_base'): continue
        try: f.update(como_catalogo(f))
        except Exception as e: res['avisos'].append(f'No se pudo preparar la ficha {f.get("fid")}: {str(e)[:60]}')
    try: de_ofertas(res, base_fids, arabes, entero)
    except Exception as e: res['avisos'].append(f'No se pudo reconocer el perfume de los productos de tienda: {str(e)[:80]}')
    ficha = next((f for f in res['fichas'] if f['exacto']), None)
    # El sugerido general: con los productos que son esa ficha (o que no se reconocieron), no con los de otro perfume.
    ofs = [o for o in res['ofertas'] if not ficha or o.get('fid') in (None, ficha['fid'])] or res['ofertas']
    res['sugerido'] = sugerido(ofs, texto, ficha, propios)
    for f in res['fichas']:
        if f.get('ya_en_base'): continue
        try: f['sugerido'] = res['sugerido'] if f is ficha else sugerido_de(f, res['ofertas'], propios)
        except Exception as e: res['avisos'].append(f'Sin precio sugerido para {f.get("nombre")}: {str(e)[:60]}')
    return res


def como_catalogo(f):
    """La ficha con lo MISMO que muestra el catálogo (1-dic, dueño: «si busco uno en internet, automáticamente tener ya
    foto, fragancias y todo lo que mostramos en el catálogo»): notas y acordes en español, familia, épocas del año,
    concentración y descripción, hechas con presentar.py, el mismo código que arma el catálogo."""
    x = {k: list(f.get(k) or []) for k in ('salida', 'corazon', 'fondo', 'acordes')}
    fam = next((P.FAMILIA[a] for a in x['acordes'] if a in P.FAMILIA), None)
    gen = f.get('genero') if f.get('genero') in P.PARA else 'unisex'
    p = {'nombre': f.get('nombre') or '', 'marca': f.get('marca') or '', 'genero': gen, 'familia': fam, 'anio': f.get('anio')}
    return {'familia': fam, 'concentracion': P.concentracion_de(p['nombre']),
            'notas_salida': ', '.join(P.lista_es(x['salida'])) or None,
            'notas_corazon': ', '.join(P.lista_es(x['corazon'])) or None,
            'notas_fondo': ', '.join(P.lista_es(x['fondo'])) or None,
            'acordes_es': [P.cap(P.tr(a)) for a in x['acordes']], 'temporadas': P.temporadas(x['acordes']),
            'descripcion': P.descripcion(p, x) if p['nombre'] else None}


def base_local():
    """fid → ficha de los 24.063 + extra, para decir «ya está en tu lista» en vez de ofrecerlo como nuevo y mostrarlo
    con sus notas, acordes, año y género (1-dic: antes solo marca y nombre); las marcas árabes (la tienda las separa);
    y lo que la tienda ya sabe de su precio (precios_propios)."""
    with gzip.open(AQUI / 'todos.json.gz', 'rt', encoding='utf-8') as fh:
        todos = json.load(fh)
    nombres = json.loads((AQUI / 'nombres.json').read_text(encoding='utf-8')) if (AQUI / 'nombres.json').exists() else {}
    campos = ('genero', 'anio', 'acordes', 'salida', 'corazon', 'fondo', 'votos', 'nota')
    fids = {int(x['fid']): {'marca': nombres.get(str(x['fid']), {}).get('marca', x.get('marca_slug')),
                            'nombre': nombres.get(str(x['fid']), {}).get('nombre', x.get('nombre_slug')),
                            **{k: x.get(k) for k in campos}} for x in todos}
    for arch in ('extra.json', 'extra_internet.json'):
        if (AQUI / arch).exists():
            for x in json.loads((AQUI / arch).read_text(encoding='utf-8')):
                fids[int(x['fid'])] = {'marca': x['marca'], 'nombre': x['nombre'], **{k: x.get(k) for k in campos}}
    arabes = {x['marca_slug'] for x in todos if x.get('arabe')}
    try: propios = precios_propios()
    except Exception as e:
        print('buscar en internet: no se leyeron los precios propios (el sugerido saldrá solo de las tiendas):', e)
        propios = None
    return fids, arabes, propios


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if '--probar' in sys.argv:
        texto = sys.argv[sys.argv.index('--probar') + 1]
        print(json.dumps(buscar(texto, *base_local()), ensure_ascii=False, indent=1)); return
    # 1-dic (dueño: «¿puedes hacer más rápida la búsqueda?»): antes se miraba busquedas.json una vez por vuelta de
    # reconstruir.sh (cada 5 minutos), así que el celular esperaba hasta 5 min aunque la búsqueda tarda segundos. Ahora
    # cada vuelta se queda VIGILANDO ~4 min 30 s, mirando cada 3 s (1-dic noche: antes 8). La siguiente
    # vuelta la vuelve a lanzar reconstruir.sh (el candado buscar.lock evita que corran dos a la vez).
    # Coste: una consulta a GitHub cada 3 s, pero «¿cambió algo?» con la huella del archivo (ETag): si no cambió, GitHub
    # contesta 304 sin mandar el archivo y NO la cuenta en el cupo de 5.000 por hora (medido con gh api rate_limit).
    fin = time.time() + (0 if '--una' in sys.argv else VIGILAR)
    cache = {}
    while True:
        atender(cache)
        if time.time() + ESPERA > fin: return
        time.sleep(ESPERA)


def atender(cache):
    # Se pregunta «¿cambió desde la última vez?» (If-None-Match con la huella anterior). Sin cambios GitHub contesta 304
    # (gh sale con código 1) y no se baja nada: así mirar cada 3 s es barato.
    previa = ['-H', f'If-None-Match: {cache["etag"]}'] if cache.get('etag') else []
    cod, out, err = gh('-i', *previa, f'repos/{REPO}/contents/{ARCHIVO}?ref={RAMA}')
    cab, _, cuerpo = out.replace('\r\n', '\n').partition('\n\n')
    if ' 304' in cab.split('\n', 1)[0]: return
    if cod or not cuerpo.strip():
        if '404' in err or 'Not Found' in err or ' 404' in cab[:40]: return   # todavía nadie buscó nada: no hay archivo
        print(f'buscar en internet: no se pudo leer {ARCHIVO} ({err.strip()[:120]})'); return
    etag = next((l.split(':', 1)[1].strip() for l in cab.split('\n') if l.lower().startswith('etag:')), '')
    j = json.loads(cuerpo)
    datos = json.loads(base64.b64decode(j['content']).decode('utf-8'))
    if not isinstance(datos, dict): datos = {'busquedas': datos if isinstance(datos, list) else []}   # archivo con otra forma: no reventar
    pend = [b for b in datos.get('busquedas', []) if b.get('estado') == 'pendiente'][:POR_VUELTA]
    if not pend: cache['etag'] = etag; return
    if 'base' not in cache: cache['base'] = base_local()      # 24.063 perfumes: se leen una vez por vuelta, no cada 8 s
    fids, arabes, propios = cache['base']
    hechas = {}
    for b in pend:
        t0 = time.time()
        r = buscar(b.get('texto', ''), fids, arabes, propios)
        hechas[b['id']] = {'estado': 'lista', 'resultado': r, 'hecha': datetime.now(timezone.utc).isoformat(timespec='seconds')}
        print(f'buscar en internet: «{b.get("texto")}» → {len(r["fichas"])} fichas, {len(r["ofertas"])} precios, '
              f'{len(r["avisos"])} avisos ({time.time() - t0:.0f} s)')
    # Se vuelve a leer justo antes de escribir: el teléfono pudo anotar otra búsqueda mientras esto buscaba.
    for intento in range(3):
        cod, out, err = gh(f'repos/{REPO}/contents/{ARCHIVO}?ref={RAMA}')
        if cod: print(f'buscar en internet: no se pudo releer ({err.strip()[:100]})'); return
        j = json.loads(out)
        datos = json.loads(base64.b64decode(j['content']).decode('utf-8'))
        if not isinstance(datos, dict): datos = {'busquedas': datos if isinstance(datos, list) else []}   # archivo con otra forma: no reventar
        for b in datos.get('busquedas', []):
            if b.get('id') in hechas and b.get('estado') == 'pendiente': b.update(hechas[b['id']])
        datos['busquedas'] = sorted(datos.get('busquedas', []), key=lambda b: b.get('pedida', ''))[-GUARDAR:]
        cuerpo = {'message': f'Búsqueda en internet: {len(hechas)} lista(s)', 'branch': RAMA, 'sha': j['sha'],
                  'content': base64.b64encode((json.dumps(datos, ensure_ascii=False, indent=1) + '\n').encode('utf-8')).decode(),
                  'committer': {'name': 'Le Parfum', 'email': 'tienda@localhost'}}
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(cuerpo, f); ruta = f.name
        cod, _, err = gh('-X', 'PUT', f'repos/{REPO}/contents/{ARCHIVO}', '--input', ruta)
        Path(ruta).unlink(missing_ok=True)
        if not cod: return
        time.sleep(2)
    print(f'buscar en internet: no se guardó el resultado (se repite en la siguiente vuelta): {err.strip()[:120]}')


if __name__ == '__main__':
    main()
