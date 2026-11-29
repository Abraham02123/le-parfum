# Busca el PRECIO ORIGINAL (sin descuento) de cada perfume de ../precios.csv en Liverpool, tamaño ~100 ml (29-nov).
# Pedido del dueño (28-nov): «el precio por perfume de caja es del 55 % al 75 % del precio original que están en las
# páginas oficiales y tiendas departamentales, y sueltos del 32 % al 52 %»; tamaño: «por mientras de 100 ml (o tamaño
# estándar)». Este guion solo TRAE el precio de tienda; el cálculo de nuestros precios lo hace calcular_precios.py.
#
# Cómo elige (y por qué):
#  · busca «marca + nombre» en liverpool.com.mx y se queda con los productos de esa marca cuyo título trae TODAS las
#    palabras del nombre; descarta sets, recargas, cremas, desodorantes, miniaturas.
#  · entre esos, el de menos palabras de más (así «Alien» no toma «Alien Goddess»); si el nombre dice la concentración
#    (Eau de Parfum, Elixir…) se exige la misma.
#  · de cada producto toma el tamaño más cercano a 100 ml y el «precio antes» MÁS ALTO de sus ofertas: en Liverpool
#    venden otras tiendas además de Liverpool y cada una pone su «precio antes» (Alien 90 ml: de 2.033 a 3.029); el más
#    alto es el que más se acerca al precio oficial de la marca.
#  · todo lo que no queda claro sale marcado en la columna «duda», para que el dueño lo revise.
# Uso:  python -I precio_tienda.py            (lo ya bajado queda en precio_tienda/ y no se vuelve a pedir)
#       python -I precio_tienda.py --solo 707  (un perfume, para probar)
import csv, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
CACHE = AQUI / 'precio_tienda'          # v1 (29-nov 00:05): un archivo por perfume; de ahí solo se reaprovechan las fichas
CACHE_B = AQUI / 'precio_tienda_busq'    # v2: lo que devuelve cada búsqueda, para poder cambiar la regla sin volver a pedir
CACHE_F = AQUI / 'precio_tienda_fichas'  # v2: cada página de producto
for _c in (CACHE, CACHE_B, CACHE_F): _c.mkdir(exist_ok=True)
SALIDA = AQUI / 'precio_tienda.csv'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'

def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
    return ['1' if w == 'one' else w for w in re.sub(r'[^a-z0-9]+', ' ', s.replace('&', ' ')).split()]

# Palabras que no distinguen un perfume de otro (concentración, género, artículos).
VACIAS = set('eau de du des d l la le les el the of a parfum perfume toilette cologne colonia edp edt para pour homme femme '
             'hombre mujer men women man woman unisex him her for spray vaporizador natural ml by en y and et'.split())
# Si el título trae una de estas, no es el frasco normal.
FUERA = set('set estuche kit refill recarga recambio body corporal crema desodorante deo gel shower locion lotion mini '
            'miniatura travel viaje tester bruma mist hair cabello balsamo aftershave after shave jabon soap coffret '
            'vela candle muestra sample duo trio paquete pack minis rollerball roll '
            # v2 (29-nov): la v1 tomó una máscara de pestañas por el perfume Hypnose
            'mascara pestanas labial maquillaje esmalte polvo rimel delineador sombra base gloss'.split())
# Palabras de más que NO cambian el perfume (v2): Liverpool escribe «Replica By The Fireplace», «212 NYC Men»,
# «Collection». Cualquier OTRA palabra de más es otro perfume (v1 tomó «Pink Sugar Red Velvet» por «Pink Sugar» y
# «1 Million Night Elixir» por «1 Million Parfum»): se descarta.
INOCUAS = set('replica collection coleccion fragance fragancia nyc edicion original vaporizador nuevo new'.split())
ALIAS_MARCA = {'yves saint laurent': ['ysl', 'yves'], 'giorgio armani': ['armani'], 'dolce gabbana': ['dolce', 'gabbana', 'd g'],
               'hugo boss': ['boss', 'hugo'], 'mugler': ['thierry'], 'carolina herrera': ['herrera'], 'jean paul gaultier': ['gaultier', 'jpg'],
               'paco rabanne': ['rabanne'], 'rabanne': ['paco'], 'calvin klein': ['klein', 'ck'], 'ralph lauren': ['ralph', 'lauren'],
               'donna karan': ['dkny', 'dk'], 'britney spears': ['b', 'spears'], 'juicy couture': ['j', 'couture'],
               'oscar de la renta': ['odlr']}

def conc_de(txt):
    t = ' '.join(norm(txt))
    for pat, c in (('extrait', 'extrait'), ('eau de parfum', 'edp'), (' edp', 'edp'), ('eau de toilette', 'edt'), (' edt', 'edt'),
                   ('eau de cologne', 'colonia'), ('colonia', 'colonia'), ('cologne', 'colonia'), ('elixir', 'parfum'), ('parfum', 'parfum'), ('perfume', 'parfum')):
        if pat in ' ' + t: return c
    return None

def pedir(url, intentos=3):
    for k in range(intentos):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'es-MX,es;q=0.9'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            ultimo = e; time.sleep(3 * (k + 1))
    raise RuntimeError(f'{url}: {ultimo}')

def json_tras(t, clave):
    i = t.find(clave)
    if i < 0: return None
    j = i + len(clave)
    return json.JSONDecoder().raw_decode(t[j:])[0]

def _guardado(carpeta, clave, hacer):
    import hashlib
    ruta = carpeta / (hashlib.sha1(clave.encode()).hexdigest()[:16] + '.json')
    if ruta.exists(): return json.loads(ruta.read_text(encoding='utf-8'))
    v = hacer(); ruta.write_text(json.dumps(v, ensure_ascii=False), encoding='utf-8'); return v

def buscar(q):
    def hacer():
        t = pedir('https://www.liverpool.com.mx/tienda?s=' + urllib.parse.quote_plus(q)).replace('\\"', '"')
        regs = json_tras(t, '"records":') or []
        return [{k: r.get(k) for k in ('productId', 'title', 'brand', 'seller')} for r in regs]
    return _guardado(CACHE_B, q.lower().strip(), hacer)

def ficha(pid):
    return _guardado(CACHE_F, str(pid), lambda: _ficha(pid))

def _ficha(pid):
    time.sleep(0.8)
    t = pedir(f'https://www.liverpool.com.mx/tienda/pdp/x/{pid}').replace('\\"', '"')
    # los tamaños del producto: la primera lista «variants» que trae skuId (las de antes son de productos relacionados)
    i = t.find('"variants":[{"skuId"')
    vari = json.JSONDecoder().raw_decode(t[i + len('"variants":'):])[0] if i >= 0 else []
    ofertas = (json_tras(t, '"offersInfo":') or {}).get('offers', [])
    conc = re.search(r'"Grado de concentraci.n","value":"([^"]+)"', t)
    cont = re.search(r'"name":"Contenido","value":"([^"]+)"', t)
    return {'variantes': [{'ml': v.get('dimensions'), 'antes': v.get('priceInfo', {}).get('listPrice', {}).get('price'),
                           'sku': v.get('skuId')} for v in vari if isinstance(v, dict)],
            'ofertas': [{'vendedor': o.get('sellerName'), 'antes': o.get('priceInfo', {}).get('listPrice', {}).get('price')} for o in ofertas],
            'concentracion': conc.group(1) if conc else None, 'contenido': cont.group(1) if cont else None}

def ml_de(s):
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*ml', str(s or '').lower())
    return float(m.group(1).replace(',', '.')) if m else None

def marca_ok(nuestra, suya):
    a, b = ' '.join(norm(nuestra)), ' '.join(norm(suya))
    if not b: return False
    if a in b or b in a: return True
    for alias in ALIAS_MARCA.get(a, []):
        if alias in b.split() or alias == b: return True
    fuertes = [w for w in a.split() if len(w) >= 4]
    return any(w in b.split() for w in fuertes)

def genero_de(tt):
    s = set(tt)
    if 'unisex' in s: return None
    if s & {'mujer', 'femme', 'her', 'women', 'woman', 'ella', 'elle'}: return 'mujer'
    if s & {'hombre', 'homme', 'men', 'him', 'man', 'uomo'}: return 'hombre'
    return None

ESTUCHE = {'kit', 'estuche', 'set'}

def candidatos(fila, registros, kit=False):
    # kit=True (29-nov 16:50): segunda vuelta para los que Liverpool no vende en frasco solo. Acepta el estuche de regalo
    # («Kit eau de toilette Ch para mujer», 3.400): Liverpool lo vende al precio del frasco (el kit de CH Men cuesta 2.850,
    # igual que su frasco de 100 ml). El dueño: «si precio liverpool esta en 3400, no puede haber errores».
    marca_t = set(norm(fila['marca'])) | set(ALIAS_MARCA.get(' '.join(norm(fila['marca'])), []))
    nombre_n = ' '.join(norm(fila['nombre']))
    nuestra_conc = conc_de(fila['nombre'])
    # «Le Beau Le Parfum», «Scandal Le Parfum»: es el nombre de la versión, no la concentración (Liverpool la titula
    # «Eau de parfum Le Beau Le Parfum»). Se exige la frase entera en el título y no se compara la concentración.
    frase = 'le parfum' if 'le parfum' in nombre_n else None
    if frase: nuestra_conc = None
    salida = []
    for r in registros:
        titulo = r.get('title') or ''
        tt = norm(titulo)
        suya_t = set(norm(r.get('brand') or ''))
        # la marca: la nuestra, un alias, o la que Liverpool pone está dentro de nuestro nombre (DKNY, Emporio Armani)
        if not (marca_ok(fila['marca'], r.get('brand') or '') or (suya_t and suya_t <= set(norm(fila['nombre'])) | marca_t)): continue
        if (FUERA - (ESTUCHE if kit else set())) & set(tt) or (kit and not ESTUCHE & set(tt)) or any(re.fullmatch(r'\d+pc|cnav\d*', w) for w in tt): continue
        # 29-nov 17:50: «Perfume The Most Wanted para hombre», «Perfume Ralph's Club…»: Liverpool a veces no pone la
        # concentración en el título sino «Perfume». Cremas, brumas y sets ya quedaron fuera por FUERA.
        if not (conc_de(titulo) or {'extracto', 'fragancia', 'agua', 'perfume'} & set(tt)): continue   # tiene que ser un perfume
        ignorar = VACIAS | marca_t | suya_t | INOCUAS | (ESTUCHE if kit else set())
        nombre_t = [w for w in norm(fila['nombre']) if w not in ignorar]
        # 29-nov 17:50: el nombre es la marca + palabras de género («Versace pour Homme», «Hugo Man», «Azzaro pour
        # Homme»). Antes se descartaba siempre y 77 perfumes de la tienda quedaban sin precio aunque Liverpool los vende
        # («Eau de toilette Pour Homme para hombre», VERSACE). Ahora se acepta SOLO si el título trae esas mismas palabras
        # y ninguna otra (abajo, de_mas vacío): «Eau de toilette para Hombre» a secas NO vale para «Hugo Man».
        genericas = [w for w in norm(fila['nombre']) if w not in marca_t | suya_t | INOCUAS and w in VACIAS - {'eau', 'de', 'du', 'des', 'd', 'l', 'la', 'le', 'les', 'el', 'the', 'of', 'a', 'parfum', 'perfume', 'toilette', 'cologne', 'colonia', 'edp', 'edt', 'spray', 'vaporizador', 'natural', 'ml', 'en', 'y', 'and', 'et'}]
        if not nombre_t and not genericas: continue   # el nombre es solo la marca («Prada», «Tous»): no se sabe cuál es; a mano
        if not all(w in tt for w in (nombre_t or genericas)): continue
        if kit and ({'y', 'and', 'con'} & set(tt) or any(nombre_t.count(w) > tt.count(w) for w in nombre_t)):
            continue   # estuche de DOS perfumes («Club De Nuit Intense Y Club De Nuit W») o nombre incompleto («I Love Love» ≠ «i love»)
        if frase and frase not in ' '.join(tt): continue
        g = genero_de(tt)
        if g and fila.get('genero') in ('hombre', 'mujer') and g != fila['genero']: continue   # 212 Men ≠ 212 NYC para mujer
        su_conc = conc_de(titulo)
        # «Eau de parfum One Million Parfum»: el título empieza por la concentración y después repite «Parfum» del nombre
        resto = tt[3:] if tt[:2] == ['eau', 'de'] else tt[1:]
        if nuestra_conc and su_conc and nuestra_conc != su_conc and not ('parfum' in norm(fila['nombre']) and 'parfum' in resto): continue
        de_mas = [w for w in tt if w not in ignorar and w not in nombre_t and not w.isdigit() and len(w) > 1]
        if not nombre_t:   # nombre genérico (ver arriba): más estricto, una letra suelta o «Colonia» ya es otro perfume
            de_mas = [w for w in tt if w not in ignorar and not w.isdigit()]   # «Man X» ≠ «Man» (Halloween)
            if {'colonia', 'cologne'} & set(tt) and not {'colonia', 'cologne'} & set(norm(fila['nombre'])):
                continue   # «Colonia Homme» es Dior Homme Cologne, otro perfume, no Dior Homme
        if de_mas: continue       # otra versión del perfume (ver INOCUAS)
        salida.append({'pid': r['productId'], 'titulo': titulo, 'marca_suya': r.get('brand'), 'de_mas': de_mas, 'conc': su_conc,
                       'vende_liverpool': 'liverpool' in [str(s).lower() for s in (r.get('seller') or [])]})
    return salida, None, nuestra_conc

def precio_100(f):
    # tamaño más cercano a 100 ml; a igual distancia, el más grande (es el frasco estándar de tienda)
    tams = {}
    for v in f['variantes']:
        ml = ml_de(v['ml']) or (ml_de(f['contenido']) if len(f['variantes']) == 1 else None)
        if ml and v['antes']: tams.setdefault(ml, []).append(v['antes'])
    if not tams and ml_de(f['contenido']):
        tams[ml_de(f['contenido'])] = []
    if not tams: return None, None
    ml = min(tams, key=lambda m: (abs(m - 100), -m))
    precios = list(tams[ml])
    # las ofertas de otros vendedores son del tamaño que la página muestra primero: solo cuentan si hay un tamaño
    if len(f['variantes']) <= 1: precios += [o['antes'] for o in f['ofertas'] if o['antes']]
    return ml, (max(precios) if precios else None)

def uno(fila, kit=False):
    # v2: varias consultas, de la más precisa a la más suelta; se para en la primera que da el mismo perfume
    marca_t = set(norm(fila['marca'])) | set(ALIAS_MARCA.get(' '.join(norm(fila['marca'])), []))
    solo = ' '.join(w for w in norm(fila['nombre']) if w not in marca_t)
    consultas = [f"{fila['marca']} {fila['nombre']}", fila['nombre'] + ' perfume', f"{fila['marca']} {solo}", solo]
    vistas, cands, regs = [], [], []
    for q in consultas:
        if not q.strip() or q.lower() in vistas: continue
        vistas.append(q.lower())
        regs = buscar(q)
        cands, _, _ = candidatos(fila, regs, kit)
        if cands: break
    res = {'kit': kit, 'id': fila['id'], 'consulta': vistas[-1] if vistas else '', 'n_resultados': len(regs), 'candidatos': cands[:8], 'fichas': {}}
    for c in cands[:5]:
        try: res['fichas'][c['pid']] = ficha(c['pid'])
        except Exception as e: res['fichas'][c['pid']] = {'error': str(e)}
    return res

def decidir(fila, res):
    cands = res['candidatos']
    if not cands: return {'duda': 'no encontrado en Liverpool'}
    mejor = 0
    opciones = []
    for c in cands:
        if len(c['de_mas']) != mejor: continue
        f = res['fichas'].get(c['pid'])
        if not f or 'error' in f: continue
        ml, antes = precio_100(f)
        if res.get('kit') and not antes:   # el estuche no dice tamaño: se toma su precio como el del frasco de 100 ml
            antes = max([v['antes'] for v in f['variantes'] if v['antes']] or [None]); ml = 100 if antes else None
        if antes: opciones.append({**c, 'ml': ml, 'antes': antes, 'conc_ficha': f.get('concentracion')})
    if not opciones: return {'duda': 'encontrado sin precio ni tamaño'}
    for o in opciones: o['c'] = conc_de(o['conc_ficha'] or '') or o['conc'] or '?'
    concs = {o['c'] for o in opciones}
    # Si el nombre no dice la concentración y Liverpool vende varias, se toma la más suave: el nombre a secas suele ser
    # el original y las versiones más fuertes salen después como «Eau de Parfum», «Parfum», «Elixir» (Acqua di Giò es
    # el Eau de Toilette; sin esto tomaba el Parfum a 4.350 por ser el más caro). Queda marcado como duda.
    rango = {'colonia': 0, 'edt': 1, 'edp': 2, 'parfum': 3, 'extrait': 4, '?': 2}
    nuestra = conc_de(fila['nombre'])
    # el más cercano a 100 ml; luego la concentración; a igualdad, el precio antes más alto (el más cercano al oficial)
    o = min(opciones, key=lambda o: (0 if nuestra else rango[o['c']], abs(o['ml'] - 100), -o['antes']))
    dudas = []
    if mejor: dudas.append('el título trae palabras de más: ' + ' '.join(o['de_mas']))
    if len(concs) > 1 and not conc_de(fila['nombre']): dudas.append('hay varias concentraciones: ' + '/'.join(sorted(concs)))
    if res.get('kit'): dudas.append('estuche de regalo: Liverpool no vende el frasco solo; se usó el precio del estuche')
    if o['ml'] != 100: dudas.append(f"no hay de 100 ml: se usó {o['ml']:g} ml")
    return {'precio_tienda': int(round(o['antes'])), 'ml': int(o['ml']) if o['ml'] == int(o['ml']) else o['ml'], 'titulo_liverpool': o['titulo'],
            'url': f"https://www.liverpool.com.mx/tienda/pdp/x/{o['pid']}", 'vende_liverpool': 'si' if o['vende_liverpool'] else 'no',
            'concentracion': o['c'], 'duda': ' · '.join(dudas)}

def main():
    filas = list(csv.DictReader(open(RAIZ / 'precios.csv', encoding='utf-8')))
    genero = dict(re.findall(r'"id":(\d+),[^\n]*?"genero":"([^"]*)"', (RAIZ / 'catalogo.js').read_text(encoding='utf-8')))
    for fl in filas: fl['genero'] = genero.get(fl['id'].strip(), '')
    # 29-nov (alt): --nombres archivo.csv busca SOLO esos ids con su columna nombre_busqueda y escribe a precio_tienda_alt.csv
    destino = SALIDA
    if '--nombres' in sys.argv:
        alt = {r['id'].strip(): r['nombre_busqueda'].strip() for r in csv.DictReader(open(sys.argv[sys.argv.index('--nombres') + 1], encoding='utf-8'))}
        filas = [{**f, 'nombre': alt[f['id'].strip()]} for f in filas if f['id'].strip() in alt]
        destino = AQUI / 'precio_tienda_alt.csv'
    if '--solo' in sys.argv:
        ids = set(sys.argv[sys.argv.index('--solo') + 1].split(','))
        filas = [f for f in filas if f['id'] in ids]
    hechos = 0; errores = []
    def trabajo(f):
        try: return f, uno(f), None
        except Exception as e: return f, None, str(e)
    filas_salida = []
    with ThreadPoolExecutor(3) as ex:
        for f, res, err in ex.map(trabajo, filas):
            hechos += 1
            if err: errores.append((f['id'], err)); d = {'duda': 'error al bajar: ' + err[:120]}
            else: d = decidir(f, res)
            filas_salida.append({'id': f['id'], 'marca': f['marca'], 'nombre': f['nombre'], 'visible': f['visible'], **d})
            if hechos % 25 == 0: print(f'{hechos}/{len(filas)} · errores {len(errores)}', flush=True)
    cols = ['id', 'marca', 'nombre', 'visible', 'precio_tienda', 'ml', 'concentracion', 'vende_liverpool', 'titulo_liverpool', 'url', 'duda']
    if '--solo' not in sys.argv:
        with open(destino, 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(filas_salida)
    con = sum(1 for x in filas_salida if x.get('precio_tienda'))
    print(f'LISTO: {len(filas_salida)} perfumes · con precio {con} · sin precio {len(filas_salida) - con} · errores {len(errores)}')
    if '--solo' in sys.argv:
        for x in filas_salida: print(json.dumps(x, ensure_ascii=False))

if __name__ == '__main__':
    main()
