# Segunda vuelta de Liverpool (29-nov 16:50): a los perfumes que precio_tienda.py no encontró en frasco solo, les busca el
# ESTUCHE de regalo («Kit …») y usa su precio. Motivo: el dueño vio el CH de mujer en Liverpool a 3.400 (es el kit; el
# frasco solo no lo venden) y la tienda lo tenía solo con Amazon. El kit de CH Men cuesta 2.850, igual que su frasco.
# Solo toca las filas SIN precio de datos/precio_tienda.csv (las demás, incluidas las que vinieron de nombres alternativos,
# no se tocan). La duda de esas filas dice «estuche de regalo…» y calcular_precios.py lo pasa a la columna «liverpool estuche».
# Uso: python -I liverpool_estuches.py [--probar]   (--probar: imprime y no escribe)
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
# 29-nov 17:50: ANTES del estuche, otra vuelta buscando el FRASCO con la regla de nombres nueva de precio_tienda.py
# (nombre = marca + género, «Versace pour Homme»; títulos «Perfume …»). Las búsquedas están guardadas: casi no pide nada.
nuevos = {False: 0, True: 0}
for kit in (False, True):
    for f in filas:
        if f['precio_tienda'] or f['id'] not in nuestras: continue
        fila = {**nuestras[f['id']], 'genero': genero.get(f['id'], '')}
        try: d = T.decidir(fila, T.uno(fila, kit=kit))
        except Exception as e: print(f"ERROR {f['id']} {f['nombre']}: {str(e)[:80]}"); continue
        if d.get('precio_tienda'):
            nuevos[kit] += 1
            print(f"{'ESTUCHE' if kit else 'FRASCO '} {f['id']} {f['marca']} {f['nombre']} ({nuestras[f['id']].get('visible')}) → {d['precio_tienda']} · {d['ml']} ml · {d['vende_liverpool']} · {d['titulo_liverpool']} · {d['url']}")
            f.update({k: d.get(k, '') for k in cols if k in d})   # en memoria: la vuelta del estuche ya no lo repite
print('encontrados en frasco:', nuevos[False], '· en estuche:', nuevos[True])
if '--probar' not in sys.argv:
    with open(ruta, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(filas)
    print('escrito', ruta)
