# Convierte la lista de precios de otras tiendas que trajo el dueño (29-nov 21:53) en datos/precio_otras_tiendas.csv.
# Orden del dueño: «utiliza esta lista de precios para los que no tienen precios liverpool y faltan en general».
# Solo se usa en calcular_precios.py para los perfumes SIN precio de Liverpool: Liverpool sigue mandando.
# Lee  datos/otras_tiendas_lista_dueno_20261129.txt  (la lista tal cual la pegó) y ../precios.csv (para el id).
# Escribe datos/precio_otras_tiendas.csv: id, marca, nombre, precio_otra, tienda_otra, nota.
#   «No disponible…» o «sin precio público» = sin precio (el perfume sigue estimado por su marca).
#   «Pack de 2» = el precio se divide entre 2 (es el precio de dos frascos).
import csv, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FUENTE = AQUI / 'otras_tiendas_lista_dueno_20261129.txt'


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    filas = list(csv.DictReader((AQUI.parent / 'precios.csv').read_text(encoding='utf-8-sig').splitlines()))
    por_nombre = {}
    for r in filas:
        por_nombre.setdefault((norm(r['marca']), norm(r['nombre'])), []).append(r['id'].strip())
    out, sin_id, dobles, con_precio = [], [], [], 0
    for linea in FUENTE.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d+)\. (.+?) — (.+?): (.*)$', linea)
        if not m:
            continue
        n, marca, nombre, resto = m.groups()
        ids = por_nombre.get((norm(marca), norm(nombre)), [])
        if len(ids) != 1:
            (sin_id if not ids else dobles).append(f'{n}. {marca} — {nombre} → {ids}')
            continue
        precio, tienda, nota = '', '', resto
        p = re.match(r'^\$([\d,]+(?:\.\d+)?) MXN \(([^)]+)\)', resto)
        if p:   # solo si la línea EMPIEZA con el precio: «No disponible (… en Coppel a $1,644)» es otro producto
            v = float(p.group(1).replace(',', ''))
            tienda = p.group(2)
            if re.search(r'pack de 2', tienda, re.I):
                v, tienda = v / 2, re.sub(r'\s*-\s*pack de 2', '', tienda, flags=re.I)
                nota = 'precio de 2 frascos dividido entre 2'
            else:
                nota = ''
            precio = str(round(v))
            con_precio += 1
        out.append({'id': ids[0], 'marca': marca, 'nombre': nombre, 'precio_otra': precio, 'tienda_otra': tienda, 'nota': nota})
    with open(AQUI / 'precio_otras_tiendas.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['id', 'marca', 'nombre', 'precio_otra', 'tienda_otra', 'nota'])
        w.writeheader()
        w.writerows(out)
    print(f'líneas con id {len(out)} · con precio {con_precio} · sin precio {len(out) - con_precio} · sin id {len(sin_id)} · id doble {len(dobles)}')
    for x in sin_id + dobles:
        print('  NO CASA', x)


if __name__ == '__main__':
    main()
