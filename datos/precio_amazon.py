# Precio en Amazon México, para el promedio entre tiendas (29-nov, pedido del dueño: «basate en un promedio entre
# tiendas departamentales, tiendas oficiales, amazon, mercado libre, supermercados»; reparto 65 % departamentales /
# 35 % Amazon, mensaje del 29-nov 12:40). Mercado Libre, Walmart, Sam's y la tienda oficial bloquean a los programas
# («verifica tu identidad»): no se fuerzan, se usa lo que sí deja ver la página.
#
# Cómo: pide la página de búsqueda de Amazon como cualquier lector (la misma petición simple que usa Liverpool,
# L.pedir). 29-nov 13:30: así tarda 1,2 s por búsqueda contra unos 21 s con Edge sin ventana (medido), y Amazon
# entrega los 60 resultados en la página. Sin trucos para esconder que es automático: si Amazon pide comprobar que
# no es un robot, se para y lo dice. (Google Shopping se probó como atajo a varias tiendas: responde una página que
# exige JavaScript y no trae precios; descartado 29-nov.)
# De cada búsqueda guarda TODOS los resultados (título y precio) en precio_amazon_busq/: la regla de «mismo perfume»
# se puede cambiar sin volver a pedir nada.
#
# Mismo perfume en Amazon (más suelto que Liverpool porque Amazon mete descripción en el título: «Fragancia Floral
# Frutal, Notas de Frutos Rojos»): misma marca, todas las palabras del nombre, ninguna palabra de otra versión
# (las de otros nombres de la misma marca en el catálogo + intense, elixir, night, blush…), misma concentración y
# género si los dice, ni sets, ni testers, ni «inspirado en». Y el MISMO tamaño que el precio de la tienda
# departamental (100 ml si no hay): no se mezclan tamaños.
# Precio de Amazon = la mediana de los que coinciden (un vendedor raro no lo mueve).
# Guarda de cordura: un resultado a menos del 25 % del precio departamental no es el frasco normal (muestra, imitación).
# (Con 35 % se caía Bright Crystal 90 ml EDT: 1.317 en Amazon contra 4.000 «precio antes» de Liverpool, 29-nov.)
#
# Uso: python -I precio_amazon.py [--solo id1,id2] [--sin-bajar] [--pausa segundos]   (--sin-bajar: solo con lo ya guardado)
import csv, hashlib, html, json, os, re, statistics, subprocess, sys, time, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import precio_tienda as L   # noqa: E402

AQUI = L.AQUI
CACHE = AQUI / 'precio_amazon_busq'
CACHE.mkdir(exist_ok=True)
PERFIL = AQUI / 'precio_amazon_edge'
SALIDA = AQUI / 'precio_amazon.csv'
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

FUERA_AMZ = L.FUERA | set('gift regalo decant decants inspired inspirado inspirada inspiracion alternativa alternative dupe '
                          'clon clone similar compatible tipo muestras atomizador atomizer refillable sets piece pieces pzas '
                          'piezas generico generica impression replica'.split()
                          # 29-nov 16:10: «Dior J'Adore Perfumed Deodorant Spray» pasó como el perfume (1.201 contra 3.340 en
                          # Liverpool): FUERA solo tenía «desodorante/deo», no la palabra en inglés.
                          + 'deodorant deodorants antiperspirant perfumed bodymist cream hand'.split())
# palabras de otra versión del mismo perfume (si NO están en nuestro nombre)
VERSION = set('intense intenso elixir night noir absolu absolute extreme sport fresh fraiche gold oro prive blush red rojo '
              'black negro blue pink rose rouge nectar aqua acqua summer verano limited limitada platinum silver crystal '
              'bright eros legend tonic cologne absolue parfum extrait collector radiant iced ice energy lights light'.split()
              # 29-nov 16:10: versiones distintas que pasaban porque NO están en nuestro catálogo (Fantasy Circus, Cool
              # Water Oceanic, Tommy Girl Forever, Daisy Dream, Angel Stellar…). Sacadas de las palabras sobrantes de
              # los títulos aceptados (guion sobrantes.py del 29-nov).
              + ('circus hidden oceanic forever now angeles indigo purple melancholia stellar fantasm love dream fleur '
                 'sheer bleue sunlight kiss sunrise delicate berry blast creamy sunshine yellow glitter intimate island '
                 'mysterious beach naked beyond striking lavender vibe vibes ambree silverlake bowtastic lily tiger orchid '
                 'ruby dew reborn florale infrared ristretto infinite lumiere cashmere cocoa flower eclat nude sapphire '
                 'thunder miami enduring daze honey golden magic exclusif verve scarlet poudree essence society sexy oud sensual najim').split())
GENERO_EXTRA = {'caballero': 'hombre', 'caballeros': 'hombre', 'dama': 'mujer', 'damas': 'mujer'}
STD = [15, 20, 30, 35, 40, 50, 60, 75, 80, 90, 100, 110, 118, 120, 125, 150, 200]


def conc_amz(txt):
    # como L.conc_de pero sin «perfume» (en Amazon es la palabra genérica, no «parfum»)
    t = ' ' + ' '.join(L.norm(txt))
    for pat, c in ((' extrait', 'extrait'), (' eau de parfum', 'edp'), (' edp', 'edp'), (' eau de toilette', 'edt'),
                   (' edt', 'edt'), (' eau de cologne', 'colonia'), (' colonia', 'colonia'), (' elixir', 'parfum'), (' parfum', 'parfum')):
        if pat in t: return c
    return None


def tamanos(titulo):
    s = titulo.lower().replace(',', '.')
    ml = {round(float(x)) for x in re.findall(r'(\d+(?:\.\d+)?)\s*(?:ml|mililitros)\b', s)}
    for x in re.findall(r'(\d+(?:\.\d+)?)\s*(?:fl\.?\s*|fluid\s+)?(?:oz|onzas?|ounces?)\b', s):
        v = float(x) * 29.5735
        cerca = min(STD, key=lambda m: abs(m - v))
        if abs(cerca - v) <= 0.07 * cerca: ml.add(cerca)
    return ml


def edge(url):
    """El DOM de la página con Edge sin ventana. Corta a los 90 s (Edge se cuelga a veces, medido 29-nov)."""
    p = subprocess.Popen([EDGE, '--headless=new', '--disable-gpu', '--no-first-run', f'--user-data-dir={PERFIL}',
                          '--blink-settings=imagesEnabled=false', '--virtual-time-budget=8000', '--dump-dom', url],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        out, _ = p.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
        out, _ = p.communicate()
    return out.decode('utf-8', 'replace')


class Bloqueo(Exception):
    pass


def buscar(q, bajar=True):
    ruta = CACHE / (hashlib.sha1(q.lower().strip().encode()).hexdigest()[:16] + '.json')
    if ruta.exists(): return json.loads(ruta.read_text(encoding='utf-8'))
    if not bajar: return None
    time.sleep(float(sys.argv[sys.argv.index("--pausa") + 1]) if "--pausa" in sys.argv else 1.5)   # 29-nov: con 1,5 s Amazon respondió 140 páginas vacías de 2,3 KB; los reintentos van más despacio
    t = L.pedir('https://www.amazon.com.mx/s?k=' + urllib.parse.quote_plus(q), intentos=1)
    if 'captcha' in t.lower() or 'Introduce los caracteres' in t:
        raise Bloqueo('Amazon pide comprobar que no es un robot')
    bloques = re.split(r'data-component-type="s-search-result"', t)[1:]
    if not bloques and 'No hay resultados' not in t and len(t) < 50000:
        raise RuntimeError(f'página rara ({len(t)} bytes), no se guarda')
    out = []
    for b in bloques:
        tit = re.search(r'<h2[^>]*aria-label="([^"]+)"', b) or re.search(r'<h2[^>]*>.*?<span[^>]*>([^<]+)</span>', b, re.S)
        precios = [x for x in re.findall(r'class="a-offscreen">([^<]+)<', b) if 'lista' not in x.lower()]
        if not tit or not precios: continue
        try: pr = float(precios[0].replace('$', '').replace(',', '').strip())
        except ValueError: continue
        out.append({'titulo': html.unescape(tit.group(1)).strip(), 'precio': pr})
    ruta.write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
    return out


COMUNES = {'eau', 'de', 'du', 'des', 'd', 'l', 'la', 'le', 'les', 'el', 'the', 'of', 'a', 'parfum', 'perfume', 'toilette',
           'cologne', 'colonia', 'edp', 'edt', 'spray', 'vaporizador', 'natural', 'ml', 'en', 'y', 'and', 'et'}
UNIDADES = {'oz', 'onzas', 'onza', 'fl', 'ounce', 'ounces', 'mililitros', 'ml', 'pieza', 'piezas', 'pack', 'unidad'}
# adornos de los títulos de Amazon que no cambian el producto (no son otra versión)
ADORNOS = {'anuncio', 'patrocinado', 'perfumes', 'gianni', 'elegante', 'aroma', 'amaderado', 'amaderada', 'aromatico',
           'fragancia', 'original', 'nuevo', 'sellado', 'sealed'}


def coincide(fila, titulo, conc_obj, otras):
    tt = L.norm(titulo); s = set(tt)
    marca_t = set(L.norm(fila['marca']))
    alias = [set(L.norm(a)) for a in L.ALIAS_MARCA.get(' '.join(L.norm(fila['marca'])), [])]
    if not (marca_t <= s or any(a and a <= s for a in alias)): return False
    nuestras = set(L.norm(fila['nombre']))
    if (FUERA_AMZ - nuestras) & s: return False   # 29-nov: una palabra de nuestro nombre no descarta (p. ej. «Body»)
    ign = L.VACIAS | marca_t | L.INOCUAS
    nombre_t = [w for w in L.norm(fila['nombre']) if w not in ign]
    if not nombre_t:
        # 29-nov: los nombres hechos solo de marca + género («Hugo Man», «Versace pour Homme», «Azzaro pour Homme»)
        # se descartaban SIEMPRE: 79 perfumes visibles quedaban sin precio. Ahora se exigen esas palabras de género y el
        # título no puede traer ninguna palabra de más (sería otra versión: «Man X», «Homme Intense»), ni «colonia»
        # si nuestro nombre no la lleva. El nombre que es solo la marca («Prada») sigue a mano.
        genericas = [w for w in L.norm(fila['nombre']) if w not in marca_t | L.INOCUAS and w in L.VACIAS - COMUNES]
        if not genericas or not all(w in s for w in genericas): return False
        if {'colonia', 'cologne'} & s and not {'colonia', 'cologne'} & nuestras: return False
        de_mas = [w for w in tt if w not in ign and w not in nuestras and w not in UNIDADES | ADORNOS and not re.fullmatch(r'\d+(ml|oz)', w) and not w.isdigit() and len(w) > 1]
        if de_mas: return False
    elif not all(w in s for w in nombre_t): return False
    if 'le parfum' in ' '.join(L.norm(fila['nombre'])) and 'le parfum' not in ' '.join(tt): return False
    # 29-nov: «Eau Sauvage» y «Sauvage» son perfumes distintos de Dior y se mezclaban. Si nuestro nombre empieza con
    # «eau X», el título tiene que traer «eau X»; si no, el título no puede traer «eau X» (sí «X eau de …»).
    nn, txt = L.norm(fila['nombre']), ' ' + ' '.join(tt) + ' '
    if nn and nn[0] == 'eau' and len(nn) > 1 and nn[1] != 'de':
        if f' eau {nn[1]} ' not in txt: return False
    elif 'eau' not in nuestras and nombre_t and f' eau {nombre_t[0]} ' in txt: return False   # («L'Eau par Kenzo» sí lleva eau)
    if ((VERSION | otras) - nuestras - ign) & s: return False
    g = L.genero_de(tt) or next((v for k, v in GENERO_EXTRA.items() if k in s), None)
    if g and fila.get('genero') in ('hombre', 'mujer') and g != fila['genero']: return False
    su = conc_amz(titulo)
    if conc_obj and su and su != conc_obj: return False
    return True


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    bajar = '--sin-bajar' not in sys.argv
    filas = list(csv.DictReader(open(L.RAIZ / 'precios.csv', encoding='utf-8')))
    genero = dict(re.findall(r'"id":(\d+),[^\n]*?"genero":"([^"]*)"', (L.RAIZ / 'catalogo.js').read_text(encoding='utf-8')))
    for fl in filas: fl['genero'] = genero.get(fl['id'].strip(), '')
    # tamaño, concentración y precio de la tienda departamental: solo Liverpool (Palacio descartado 29-nov 13:20)
    dep = {}
    for fuente in ['precio_tienda.csv'] + (['precio_tienda_alt.csv'] if '--nombres' in sys.argv else []):
        if (AQUI / fuente).exists():
            for r in csv.DictReader(open(AQUI / fuente, encoding='utf-8')):
                if (r.get('precio_tienda') or '').strip():
                    dep[r['id']] = (float(r['ml'] or 100), conc_amz(r.get('concentracion') or '') or (r.get('concentracion') or None), float(r['precio_tienda']))
    por_marca = {}
    for fl in filas: por_marca.setdefault(' '.join(L.norm(fl['marca'])), set()).update(L.norm(fl['nombre']))
    # 29-nov (alt): --nombres archivo.csv busca SOLO esos ids con nombre_busqueda y escribe a precio_amazon_alt.csv
    # (por_marca ya se calculó con el catálogo entero, para que «otras versiones» no se pierda)
    destino = SALIDA
    if '--nombres' in sys.argv:
        alt = {r['id'].strip(): r['nombre_busqueda'].strip() for r in csv.DictReader(open(sys.argv[sys.argv.index('--nombres') + 1], encoding='utf-8'))}
        filas = [{**f, 'nombre': alt[f['id'].strip()]} for f in filas if f['id'].strip() in alt]
        destino = AQUI / 'precio_amazon_alt.csv'
    if '--solo' in sys.argv:
        ids = set(sys.argv[sys.argv.index('--solo') + 1].split(','))
        filas = [f for f in filas if f['id'] in ids]
    filas.sort(key=lambda f: f['visible'].strip().lower() != 'si')   # primero los que se ven en la tienda
    print('perfumes:', len(filas), flush=True)
    salida, errores = [], 0
    for k, f in enumerate(filas, 1):
        q = f"{f['marca']} {f['nombre']} perfume"
        try:
            regs = buscar(q, bajar)
        except Bloqueo as e:
            print('PARADO:', e, flush=True); break
        except Exception as e:
            errores += 1; salida.append({'id': f['id'], 'marca': f['marca'], 'nombre': f['nombre'], 'duda': 'error: ' + str(e)[:100]}); continue
        if k % 25 == 0: print(f'{k}/{len(filas)}', flush=True)
        if regs is None: continue
        ml_obj, conc_obj, p_dep = dep.get(f['id'], (100.0, None, None))
        conc_obj = conc_obj if conc_obj in ('edp', 'edt', 'parfum', 'colonia', 'extrait') else L.conc_de(f['nombre'])
        otras = por_marca.get(' '.join(L.norm(f['marca'])), set())
        buenos = [r for r in regs if coincide(f, r['titulo'], conc_obj, otras) and tamanos(r['titulo']) == {round(ml_obj)}]
        raros = [r for r in buenos if p_dep and r['precio'] < 0.25 * p_dep]
        buenos = [r for r in buenos if r not in raros]
        fila = {'id': f['id'], 'marca': f['marca'], 'nombre': f['nombre'], 'ml': f'{ml_obj:g}', 'n': len(buenos),
                'titulos': ' | '.join(f"{r['precio']:.0f} {r['titulo'][:70]}" for r in buenos[:6]),
                'duda': (f'{len(raros)} descartados por baratos (<25 % del departamental)' if raros else '')}
        if buenos: fila['precio_amazon'] = int(round(statistics.median(r['precio'] for r in buenos)))
        salida.append(fila)
    cols = ['id', 'marca', 'nombre', 'precio_amazon', 'ml', 'n', 'titulos', 'duda']
    if '--solo' in sys.argv:
        for x in salida: print(json.dumps(x, ensure_ascii=False))
        return
    with open(destino, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(salida)
    print(f"LISTO Amazon: {len(salida)} · con precio {sum(1 for x in salida if x.get('precio_amazon'))} · errores {errores}", flush=True)


if __name__ == '__main__':
    main()
