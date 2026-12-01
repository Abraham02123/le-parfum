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
#   2. ESTA computadora (tarea LeParfum_Buscar, cada minuto) la ve y busca:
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
# Uso a mano:  python -I datos/buscar_internet.py               (atiende lo pendiente)
#              python -I datos/buscar_internet.py --probar "khamrah dukhan"   (busca e imprime, sin GitHub)
import base64, gzip, html, json, re, subprocess, sys, tempfile, time, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import precio_tienda as L      # noqa: E402  L.pedir (petición simple con reintentos), L.json_tras, L._ficha (Liverpool)
import calcular_precios as CP  # noqa: E402  CP.precios(referencia) → (con caja, sin caja, %, %): la regla vigente
from fotos_pedidos import gh, palabras, REPO, RAMA   # noqa: E402  mismo repositorio privado y misma sesión de GitHub

ARCHIVO = 'busquedas.json'
POR_VUELTA = 2          # búsquedas por vuelta: cada una tarda ~30-60 s (pausas para que Amazon y Bing no corten)
GUARDAR = 40            # búsquedas que se conservan en el archivo (las más nuevas)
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


def por_marca(texto, pistas=()):
    """Segundo camino a la ficha cuando Bing no la da (1-dic: 3 de 10 perfumes probados, entre ellos «Armaf Odyssey
    Dubai Chocolat» y «Afnan 9pm Rebel»). Fragrantica tiene una página por marca con TODOS sus perfumes (Armaf 440,
    Afnan 175): se reconoce la marca en el texto, se abre esa página y se elige el perfume que tiene todas las palabras
    buscadas y menos palabras de sobra («Odyssey Dubai Chocolat» antes que «… Body Mist»). La lista de cada marca se
    guarda 7 días en cache_fragrantica/ para no volver a pedir 1-3 MB."""
    global _marcas
    if _marcas is None:
        with gzip.open(AQUI / 'todos.json.gz', 'rt', encoding='utf-8') as fh:
            _marcas = sorted({x['marca_slug'] for x in json.load(fh)})
    tw = palabras(texto)
    esenciales = lambda s: [w for w in s.split('-') if w not in GENERICAS] or s.split('-')
    cands = [s for s in _marcas if all(cubre([w], ' '.join(tw))[0] for w in esenciales(s))]
    cands.sort(key=lambda s: -len(esenciales(s)))           # la marca más larga primero («maison-alhambra» > «alhambra»)
    cands += [s for s in pistas if s not in cands]
    crudas = re.sub(r'[^a-z0-9 ]', ' ', texto.lower()).split()
    cands += [s for s in ('-'.join(crudas[:k]) for k in (2, 1)) if s and s not in cands]   # marcas que la base no tiene
    CACHE_MARCAS.mkdir(exist_ok=True)
    for slug in cands[:4]:
        arch = CACHE_MARCAS / (re.sub(r'[^a-z0-9-]', '_', slug)[:80] + '.json')
        if arch.exists() and time.time() - arch.stat().st_mtime < 7 * 86400:
            lista = json.loads(arch.read_text(encoding='utf-8'))
        else:
            try: t = pedir(f'https://www.fragrantica.com/designers/{slug}.html', 'en-US,en;q=0.9')
            except Exception: continue                        # 404: no es una marca de Fragrantica
            lista = sorted({(m, n, i) for m, n, i in re.findall(r'/perfume/([^/"]+)/([^/"]+)-(\d+)\.html', t)
                            if m.lower() == slug})
            arch.write_text(json.dumps(lista), encoding='utf-8')
            time.sleep(1)
        resto = [w for w in tw if not cubre([w], slug.replace('-', ' '))[0]] or tw
        mejores = []
        for m, n, i in lista:
            p, total = cubre(resto, n.replace('-', ' '))
            if p == len(resto):
                mejores.append((total - p, len(n.split('-')), i, f'https://www.fragrantica.com/perfume/{m}/{n}-{i}.html'))
        if mejores:
            mejores.sort()
            return [(i, u) for _, _, i, u in mejores[:3]]   # empate: el nombre más corto («Sauvage» antes que «Eau Sauvage»)
    return []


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
    for p, r in cands[:cuantos]:
        try: f = L._ficha(r['productId'])
        except Exception: continue
        foto = None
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
        titulo = html.unescape(tit.group(1)).strip()
        p, n = parecido(texto, titulo)
        if not n or p * 2 < n: continue
        out.append({'tienda': 'Amazon México', 'titulo': titulo, 'ml': ml_de(titulo), 'precio': pr, 'coincide': p,
                    'enlace': f'https://www.amazon.com.mx/dp/{asin.group(1)}', 'foto': foto.group(1) if foto else None})
    out.sort(key=lambda x: -x['coincide'])
    return out[:cuantos]


def sugerido(ofertas, texto):
    """La regla de la tienda sobre la mejor referencia. Orden: Liverpool con TODAS las palabras buscadas → Amazon con
    todas → Liverpool parecido → Amazon parecido (marcado «exacto: no»). Dentro de una tienda manda el parecido; a igual
    parecido, el frasco solo gana al kit (Armaf 1-dic: quitar el kit primero hacía saltar a OTRO perfume, «Odyssey para
    hombre»), y después el tamaño más cercano a 100 ml. Liverpool cobra el estuche como el frasco (mediana 1,00, 29-nov)."""
    total = len(set(palabras(texto)))
    for exacto in (True, False):
        for tienda in ('Liverpool', 'Amazon México'):
            cand = [o for o in ofertas if o['tienda'] == tienda and o.get('precio')]
            if not cand: continue
            mejor = max(o.get('coincide', 0) for o in cand)
            if exacto and mejor < total: continue
            cand = [o for o in cand if o.get('coincide', 0) == mejor]
            cand = [o for o in cand if not NO_FRASCO.search(o['titulo'])] or cand
            o = min(cand, key=lambda o: abs((o.get('ml') or 100) - 100))
            break
        else:
            continue
        break
    else:
        return None
    con, sin, _, _ = CP.precios(int(round(o['precio'])))
    return {'con': int(con), 'sin': int(sin), 'referencia': int(round(o['precio'])), 'de': tienda,
            'exacto': o.get('coincide', 0) >= total, 'ml': o.get('ml'), 'titulo': o['titulo'], 'enlace': o['enlace'],
            'kit': bool(NO_FRASCO.search(o['titulo']))}


def buscar(texto, base_fids=None, arabes=None):
    res = {'fichas': [], 'ofertas': [], 'avisos': []}
    for nombre, fn in (('Liverpool', liverpool), ('Amazon México', amazon)):
        try: res['ofertas'] += fn(texto)
        except Exception as e: res['avisos'].append(f'{nombre} no respondió: {str(e)[:80]}')
        time.sleep(2)
    res['sugerido'] = sugerido(res['ofertas'], texto)
    # Formas de pedirle a Bing la ficha, de la más literal a la más ayudada. Bing cambia lo que devuelve (Khamrah Dukhan,
    # 1-dic: «Khamrah Dukhan» no trajo su ficha y «Lattafa Khamrah Dukhan» sí): si el texto no trae la marca, se la
    # toma de la primera palabra de un producto de tienda que coincide entero.
    tw = set(palabras(texto))
    formas = [texto, texto + ' perfume notes']
    for o in res['ofertas']:
        primera = (palabras(o['titulo']) or [''])[0]
        if o.get('coincide', 0) >= len(tw) and primera and primera not in tw:
            formas.append(primera + ' ' + texto)
            break
    parte = lambda u: re.sub(r'[-/]', ' ', u.split('/perfume/')[1])
    entero = lambda u: bool(tw) and cubre(list(tw), parte(u))[0] == len(tw)
    MARCAS_VISTAS.clear()
    enl = []
    for i, q in enumerate(formas):
        if i: time.sleep(1.5)
        try:
            enl += [x for x in enlaces_bing(q) if x[0] not in dict(enl)]
        except Exception as e:
            res['avisos'].append(f'Bing no respondió: {str(e)[:80]}')
        if any(entero(u) for _, u in enl):
            break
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
    for fid, url in enl[:3]:
        if base_fids and int(fid) in base_fids:
            res['fichas'].append({'fid': int(fid), 'ya_en_base': True, 'fuente': url,
                                  'foto': f'https://fimgs.net/mdimg/perfume/375x500.{fid}.jpg', **base_fids[int(fid)]})
            continue
        time.sleep(1.5)
        try:
            f = ficha_fragrantica(fid, url)
            f['arabe'] = bool(arabes and f['marca_slug'] in arabes)
            res['fichas'].append(f)
        except Exception as e:
            res['avisos'].append(f'Fragrantica no respondió para {url}: {str(e)[:80]}')
    for f in res['fichas']:
        f['exacto'] = bool(entero(f['fuente']))
    return res


def base_local():
    """fid → marca/nombre de los 24.063 + extra, para decir «ya está en tu lista» en vez de ofrecerlo como nuevo; y las
    marcas árabes (la tienda las separa)."""
    with gzip.open(AQUI / 'todos.json.gz', 'rt', encoding='utf-8') as fh:
        todos = json.load(fh)
    nombres = json.loads((AQUI / 'nombres.json').read_text(encoding='utf-8')) if (AQUI / 'nombres.json').exists() else {}
    fids = {x['fid']: {'marca': nombres.get(str(x['fid']), {}).get('marca', x.get('marca_slug')),
                       'nombre': nombres.get(str(x['fid']), {}).get('nombre', x.get('nombre_slug'))} for x in todos}
    for arch in ('extra.json', 'extra_internet.json'):
        if (AQUI / arch).exists():
            for x in json.loads((AQUI / arch).read_text(encoding='utf-8')):
                fids[x['fid']] = {'marca': x['marca'], 'nombre': x['nombre']}
    arabes = {x['marca_slug'] for x in todos if x.get('arabe')}
    return fids, arabes


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if '--probar' in sys.argv:
        texto = sys.argv[sys.argv.index('--probar') + 1]
        print(json.dumps(buscar(texto, *base_local()), ensure_ascii=False, indent=1)); return
    cod, out, err = gh(f'repos/{REPO}/contents/{ARCHIVO}?ref={RAMA}')
    if cod:
        if '404' in err or 'Not Found' in err: return   # todavía nadie buscó nada: no hay archivo
        print(f'buscar en internet: no se pudo leer {ARCHIVO} ({err.strip()[:120]})'); return
    j = json.loads(out)
    datos = json.loads(base64.b64decode(j['content']).decode('utf-8'))
    if not isinstance(datos, dict): datos = {'busquedas': datos if isinstance(datos, list) else []}   # archivo con otra forma: no reventar
    pend = [b for b in datos.get('busquedas', []) if b.get('estado') == 'pendiente'][:POR_VUELTA]
    if not pend: return
    fids, arabes = base_local()
    hechas = {}
    for b in pend:
        t0 = time.time()
        r = buscar(b.get('texto', ''), fids, arabes)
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
