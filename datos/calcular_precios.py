# Precios de la tienda a partir del precio PROMEDIO ENTRE TIENDAS (29-nov, regla del dueño).
#
# Precio de referencia (29-nov 12:40, sus palabras: «basate en un promedio entre tiendas departamentales, tiendas
# oficiales, amazon, mercado libre, supermercados. ya que es a los precios que la gente lo compra»; reparto final:
# «hazlo 65 departamentales y demas, 35 amazon y demas»):
#     65 % la tienda departamental: Liverpool (Palacio de Hierro DESCARTADO 29-nov 13:20: bloquea a los programas con
#           «prohibido» y el dueño dijo «si palacio no deja lo descartamos y solo liverpool»)
#   + 35 % Amazon (la mediana de sus anuncios del mismo perfume y tamaño)
#   Si solo hay uno de los dos lados, ese lado vale el 100 %. Solo se promedia el MISMO tamaño (el de Liverpool; si no
#   lo tiene, el que encontró Amazon buscando 100 ml). Tienda oficial, Mercado Libre y supermercados bloquean a los programas o no
#   lo tienen: no entran (eligió «usar las que sí dejan», 29-nov).
# Redondeo (29-nov 12:40): de 50 en 50; si faltan 20 pesos o menos para el siguiente múltiplo se sube, si no se baja
# (su ejemplo: 1.680 → 1.700; 1.670 → 1.650). Reemplaza el «de 100 en 100 hacia abajo» de las 09:05.
#
# Regla (29-nov 14:05): con caja del 75 % (1.000 pesos o menos) al 40 % (6.500 o más); sin caja («suelto») del 45 %
# (1.000 o menos) al 20 % (6.000 o más). En medio baja en línea recta; arriba del tope queda fijo. Mismo precio → mismo
# porcentaje.
# (Historia del redondeo: de 50 hacia abajo → de 100 hacia abajo 09:05 → de 50 con subida 12:40.) Él eligió «los porcentajes» cuando su ejemplo (3.575) no cuadraba con el 55 %
# (7.500 × 55 % = 4.125 → 4.100).
# Cómo baja el porcentaje entre los dos extremos: parejo según el precio (en línea recta); el dueño lo confirmó el
# 29-nov: «cada perfume si tiene un precio distinto le corresponde un porcentaje proporcional».
# Extremo barato FIJO en 1.000 pesos (29-nov 09:05: «que comienze el mas barato desde 1000 pesos (no 669)»; antes era
# el perfume más barato encontrado). 1.000 o menos = 75 % / 52 % fijo, igual que arriba de 7.500 queda fijo.
#
# Cuentas EXACTAS: fracciones, nunca decimales de máquina (un 0,1 de error puede bajar 50 pesos un precio al redondear).
#
# Lee  datos/precio_tienda.csv  (lo escribe precio_tienda.py: precio antes en Liverpool, ~100 ml) y
#      datos/precio_amazon.csv (precio_amazon.py: mediana de Amazon, mismo perfume y tamaño)
# Escribe ../precios.csv: «sin caja», «con caja», «ml», y para que el dueño lo vea: «precio tienda», «porcentaje con caja»,
# «porcentaje sin caja» (no «% sin caja»: la tienda lo leía como la columna del precio, 29-nov). No toca disponible, temporadas ni visible. Los que no tienen precio de tienda quedan como estaban
# y se listan al final.
# Uso: python -I calcular_precios.py [--probar]   (--probar: imprime sin escribir)
import csv, io, sys
from fractions import Fraction as F
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
# (TOPE único de 7.500 reemplazado el 29-nov 14:05 por TOPE_CAJA y TOPE_SUELTO)
PISO = F(1000)    # de aquí para abajo 75 % / 45 % fijo
PASO = 50         # redondeo de 50 en 50
SUBE = 20         # si faltan 20 o menos para el siguiente múltiplo, se sube
PESO_DEP, PESO_AMZ = F(65, 100), F(35, 100)
# 29-nov 14:05, sus palabras: «que comienze de caja de 75 hasta 40% pero que el rango de 40% sea a partir de 6500 y de ahi
# estatico. y los de sin caja de 45 a 20 igual pero hasta 6000». Cada uno con su propio tope (antes los dos en 7.500;
# 13:20 era con caja 45-70 y sin caja 20-45; antes 55-75 y 28-48).
CAJA_MIN, CAJA_MAX, TOPE_CAJA = F(40), F(75), F(6500)
SUELTO_MIN, SUELTO_MAX, TOPE_SUELTO = F(20), F(45), F(6000)


def porcentajes(p, pmin=PISO):
    """(pct con caja, pct sin caja) exactos para un precio de tienda p."""
    def t(tope):   # 0 en 1.000 o menos, 1 en el tope o más; en medio, en línea recta
        return max(F(0), min(F(1), (F(p) - pmin) / (tope - pmin)))
    return CAJA_MAX - (CAJA_MAX - CAJA_MIN) * t(TOPE_CAJA), SUELTO_MAX - (SUELTO_MAX - SUELTO_MIN) * t(TOPE_SUELTO)


def redondear(x):
    x = F(x)
    base = (x // PASO) * PASO
    return int(base + PASO if base + PASO - x <= SUBE else base)


def leer(fuente):
    out = {}
    if not (AQUI / fuente).exists():
        return out
    col = 'precio_amazon' if 'amazon' in fuente else 'precio_tienda'
    for r in csv.DictReader((AQUI / fuente).read_text(encoding='utf-8-sig').splitlines()):
        try:
            v = int(float(r[col]))
        except (ValueError, TypeError, KeyError):
            continue
        ml = str(r.get('ml') or '').strip()
        ml = int(float(ml)) if ml.replace('.', '', 1).isdigit() else 100
        # Menos de 30 ml no es un frasco del perfume sino un estuche de viaje: Chanel Chance salió a 2.730 por
        # «20 ml», que es el paquete de 3 × 20 ml (29-nov). Se deja para ponerle precio a mano.
        if v > 0 and ml >= 30:
            out[r['id'].strip()] = (v, ml)
    return out


def referencia(liv, pal, amz):
    """(precio promedio exacto, ml, precio liverpool, palacio, amazon usados) o None."""
    ml = (liv or pal or amz or (None, None))[1]
    if ml is None:
        return None
    usa = lambda x: x[0] if x and x[1] == ml else None   # solo el mismo tamaño
    l, p, a = usa(liv), usa(pal), usa(amz)
    dep = [x for x in (l, p) if x]
    dep = F(sum(dep), len(dep)) if dep else None
    if dep is not None and a:
        ref = PESO_DEP * dep + PESO_AMZ * a
    else:
        ref = F(dep if dep is not None else a)
    return ref, ml, l, p, a


def precios(p, pmin=PISO):
    pc, ps = porcentajes(p, pmin)
    return redondear(F(p) * pc / 100), redondear(F(p) * ps / 100), pc, ps


def pct_txt(f):
    return f'{float(f):.4f}'.rstrip('0').rstrip('.').replace('.', ',')


def main():
    sys.stdout.reconfigure(encoding="utf-8")   # la consola de Windows (cp1252) no imprime «→» y con -I se ignora PYTHONIOENCODING
    probar = '--probar' in sys.argv
    liv, amz = leer('precio_tienda.csv'), leer('precio_amazon.csv')
    pal = {}   # Palacio descartado 29-nov 13:20 (bloquea con 403; orden del dueño). Para volver: leer('precio_palacio.csv')
    tienda = {}
    for i in set(liv) | set(pal) | set(amz):
        r = referencia(liv.get(i), pal.get(i), amz.get(i))
        if r:
            tienda[i] = r
    if not tienda:
        sys.exit('ninguna tienda trae precio: nada que calcular')
    print(f'con precio: Liverpool {len(liv)} · Amazon {len(amz)} · al menos uno {len(tienda)}')
    pmin = PISO

    ruta = RAIZ / 'precios.csv'
    crudo = ruta.read_bytes().decode('utf-8')
    bom = crudo.startswith('﻿')
    fin = '\r\n' if '\r\n' in crudo else '\n'
    filas = list(csv.reader(io.StringIO(crudo.lstrip('﻿'))))
    cab = filas[0]
    cab[:] = [{'% con caja': 'porcentaje con caja', '% sin caja': 'porcentaje sin caja', 'precio tienda': 'precio promedio'}.get(h, h) for h in cab]
    for nueva in ['ml', 'precio promedio', 'porcentaje con caja', 'porcentaje sin caja', 'precio liverpool', 'precio amazon']:
        if nueva not in cab:
            cab.append(nueva)
    k = {h: i for i, h in enumerate(cab)}
    sin_precio, cambiados = [], 0
    for f in filas[1:]:
        if not any(x.strip() for x in f):
            continue
        f += [''] * (len(cab) - len(f))
        i = f[k['id']].strip()
        if i not in tienda:
            sin_precio.append(f"{i} {f[k['marca']]} {f[k['nombre']]}")
            if not f[k['ml']].strip():
                f[k['ml']] = '100'
            continue
        ref, ml, l, pa, a = tienda[i]
        p = ref
        con, sin, pc, ps = precios(p, pmin)
        antes = (f[k['sin caja']], f[k['con caja']])
        f[k['sin caja']], f[k['con caja']] = str(sin), str(con)
        f[k['ml']] = str(ml)
        f[k['precio promedio']] = str(round(float(p)))
        f[k['precio liverpool']], f[k['precio amazon']] = (str(x or '') for x in (l, a))
        f[k['porcentaje con caja']], f[k['porcentaje sin caja']] = pct_txt(pc), pct_txt(ps)
        cambiados += antes != (f[k['sin caja']], f[k['con caja']])

    print(f'extremo barato fijo: {pmin} pesos o menos (75 % / 45 %) · con caja 40 % desde 6.500 · sin caja 20 % desde 6.000')
    print(f'con precio de tienda: {len(tienda)} · precios que cambian: {cambiados} · sin precio de tienda: {len(sin_precio)}')
    for ej in [500, 1000, 2000, 3000, 4000, 5000, 6000, 7500, 9000]:
        con, sin, pc, ps = precios(ej, pmin)
        print(f'  tienda {int(ej):>6} → con caja {con:>5} ({pct_txt(pc)} %) · sin caja {sin:>5} ({pct_txt(ps)} %)')
    if probar:
        return
    out = io.StringIO()
    csv.writer(out, lineterminator=fin).writerows([cab] + filas[1:])
    ruta.write_bytes((('﻿' if bom else '') + out.getvalue()).encode('utf-8'))
    (AQUI / 'sin_precio_tienda.txt').write_text('\n'.join(sin_precio) + '\n', encoding='utf-8')
    print('escrito', ruta, '· lista de los que faltan: datos/sin_precio_tienda.txt')


if __name__ == '__main__':
    main()
