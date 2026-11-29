# Segunda tienda departamental para el precio original: El Palacio de Hierro (29-nov). Solo se usa para los perfumes
# que Liverpool no tiene (precio_tienda.py deja «no encontrado»). Misma regla de «mismo perfume» que la de Liverpool
# (candidatos() de precio_tienda.py: misma marca, todas las palabras del nombre, ninguna de más, mismo género, sin
# sets ni recargas). Palacio pone el tamaño en el nombre («Perfume Acqua Di Gio Eau de Toilette, 100 ml para Hombre») y
# un solo precio por producto; comprobado igual a Liverpool en Acqua di Giò EDT 100 ml (3.070 en las dos).
# Escribe datos/precio_palacio.csv. Lo ya bajado queda en precio_palacio_busq/.
# Uso: python -I precio_palacio.py [--solo id1,id2]
import csv, html, json, re, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import precio_tienda as L   # noqa: E402

AQUI = L.AQUI
CACHE = AQUI / 'precio_palacio_busq'
CACHE.mkdir(exist_ok=True)
SALIDA = AQUI / 'precio_palacio.csv'


def pedir_p(url):
    # Palacio responde 403 de vez en cuando aunque la misma consulta pase un momento después (medido 29-nov): reintentos
    # más espaciados que los de Liverpool.
    ultimo = None
    for k in range(5):
        try: return L.pedir(url, intentos=1)
        except Exception as e: ultimo = e; L.time.sleep(15 * (k + 1))
    raise RuntimeError(str(ultimo))


def buscar(q):
    def hacer():
        L.time.sleep(1.5)   # con 3 a la vez y 0,5 s Palacio respondió 403 (29-nov)
        t = pedir_p('https://www.elpalaciodehierro.com/buscar?q=' + urllib.parse.quote_plus(q))
        out, vistos = [], set()
        for m in re.finditer(r'data-analytics="(\{&quot;product&quot;.*?)"', t, re.S):
            try:
                d = json.loads(html.unescape(m.group(1)))['product']
            except Exception:
                continue
            if d.get('id') in vistos or not d.get('price'): continue
            vistos.add(d.get('id'))
            out.append({'productId': d['id'], 'title': d.get('name') or '', 'brand': d.get('brand') or '', 'precio': d['price']})
        return out
    return L._guardado(CACHE, q.lower().strip(), hacer)


def uno(fila):
    marca_t = set(L.norm(fila['marca'])) | set(L.ALIAS_MARCA.get(' '.join(L.norm(fila['marca'])), []))
    solo = ' '.join(w for w in L.norm(fila['nombre']) if w not in marca_t)
    consultas = [f"{fila['marca']} {fila['nombre']}", f"{fila['marca']} {solo}", fila['nombre']]
    vistas = []
    for q in consultas:
        if not q.strip() or q.lower() in vistas: continue
        vistas.append(q.lower())
        regs = buscar(q)
        cands, _, _ = L.candidatos(fila, regs)
        if cands: break
    else:
        return {'duda': 'no encontrado en Palacio de Hierro'}
    precio = {r['productId']: r['precio'] for r in regs}
    rango = {'colonia': 0, 'edt': 1, 'edp': 2, 'parfum': 3, 'extrait': 4, '?': 2}
    nuestra = L.conc_de(fila['nombre'])
    ops = []
    for c in cands:
        ml = L.ml_de(c['titulo'])
        if not ml: continue
        ops.append({**c, 'ml': ml, 'antes': precio[c['pid']], 'c': c['conc'] or '?'})
    if not ops: return {'duda': 'encontrado en Palacio sin tamaño'}
    o = min(ops, key=lambda o: (0 if nuestra else rango[o['c']], abs(o['ml'] - 100), -o['antes']))
    dudas = ['precio de Palacio de Hierro (Liverpool no lo tiene)']
    if len({x['c'] for x in ops}) > 1 and not nuestra: dudas.append('hay varias concentraciones: ' + '/'.join(sorted({x['c'] for x in ops})))
    if o['ml'] != 100: dudas.append(f"no hay de 100 ml: se usó {o['ml']:g} ml")
    return {'precio_tienda': int(round(o['antes'])), 'ml': int(o['ml']) if o['ml'] == int(o['ml']) else o['ml'],
            'titulo_liverpool': o['titulo'], 'url': 'https://www.elpalaciodehierro.com/buscar?q=' + urllib.parse.quote_plus(vistas[-1]),
            'vende_liverpool': 'palacio', 'concentracion': o['c'], 'duda': ' · '.join(dudas)}


def main():
    liv = {r['id']: r for r in csv.DictReader(open(L.SALIDA, encoding='utf-8'))}
    filas = list(csv.DictReader(open(L.RAIZ / 'precios.csv', encoding='utf-8')))
    genero = dict(re.findall(r'"id":(\d+),[^\n]*?"genero":"([^"]*)"', (L.RAIZ / 'catalogo.js').read_text(encoding='utf-8')))
    for fl in filas: fl['genero'] = genero.get(fl['id'].strip(), '')
    if '--solo' in sys.argv:
        ids = set(sys.argv[sys.argv.index('--solo') + 1].split(','))
        filas = [f for f in filas if f['id'] in ids]
    else:
        filas = [f for f in filas if not (liv.get(f['id'], {}).get('precio_tienda') or '').strip()]
    print('a buscar en Palacio:', len(filas), flush=True)

    def trabajo(f):
        try: return f, uno(f)
        except Exception as e: return f, {'duda': 'error al bajar de Palacio: ' + str(e)[:120]}
    salida = []
    with ThreadPoolExecutor(1) as ex:
        for k, (f, d) in enumerate(ex.map(trabajo, filas), 1):
            salida.append({'id': f['id'], 'marca': f['marca'], 'nombre': f['nombre'], 'visible': f['visible'], **d})
            if k % 25 == 0: print(f'{k}/{len(filas)}', flush=True)
    cols = ['id', 'marca', 'nombre', 'visible', 'precio_tienda', 'ml', 'concentracion', 'vende_liverpool', 'titulo_liverpool', 'url', 'duda']
    if '--solo' in sys.argv:
        for x in salida: print(json.dumps(x, ensure_ascii=False))
        return
    with open(SALIDA, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(salida)
    print(f"LISTO Palacio: {len(salida)} buscados · con precio {sum(1 for x in salida if x.get('precio_tienda'))}")


if __name__ == '__main__':
    main()
