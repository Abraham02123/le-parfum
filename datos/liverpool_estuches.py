# Segunda vuelta de Liverpool (29-nov 16:50): a los perfumes que precio_tienda.py no encontró en frasco solo, les busca el
# ESTUCHE de regalo («Kit …») y usa su precio. Motivo: el dueño vio el CH de mujer en Liverpool a 3.400 (es el kit; el
# frasco solo no lo venden) y la tienda lo tenía solo con Amazon. El kit de CH Men cuesta 2.850, igual que su frasco.
# Solo toca las filas SIN precio de datos/precio_tienda.csv (las demás, incluidas las que vinieron de nombres alternativos,
# no se tocan). La duda de esas filas dice «estuche de regalo…» y calcular_precios.py lo pasa a la columna «liverpool estuche».
# Uso: python -I liverpool_estuches.py [--probar]
import csv, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import precio_tienda as T

sys.stdout.reconfigure(encoding='utf-8')
ruta = T.AQUI / 'precio_tienda.csv'
filas = list(csv.DictReader(open(ruta, encoding='utf-8')))
cols = list(filas[0].keys())
nuestras = {f['id'].strip(): f for f in csv.DictReader(open(T.RAIZ / 'precios.csv', encoding='utf-8-sig'))}
genero = dict(re.findall(r'"id":(\d+),[^\n]*?"genero":"([^"]*)"', (T.RAIZ / 'catalogo.js').read_text(encoding='utf-8')))
nuevos = 0
for f in filas:
    if f['precio_tienda'] or f['id'] not in nuestras: continue
    fila = {**nuestras[f['id']], 'genero': genero.get(f['id'], '')}
    try: d = T.decidir(fila, T.uno(fila, kit=True))
    except Exception as e: print(f"ERROR {f['id']} {f['nombre']}: {str(e)[:80]}"); continue
    if d.get('precio_tienda'):
        nuevos += 1
        print(f"ESTUCHE {f['id']} {f['marca']} {f['nombre']} ({f['visible']}) → {d['precio_tienda']} · {d['titulo_liverpool']} · {d['url']}")
        if '--probar' not in sys.argv: f.update({k: d.get(k, '') for k in cols if k in d})
print('encontrados en estuche:', nuevos)
if '--probar' not in sys.argv:
    with open(ruta, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(filas)
    print('escrito', ruta)
