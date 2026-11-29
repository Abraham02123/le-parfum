# Precios de la tienda a partir del precio de tienda departamental (29-nov, regla del dueño).
#
# Regla, con sus palabras: con caja del 55 % al 75 % del precio original; sin caja («suelto») del 32 % al 52 %.
# El perfume de 7.500 pesos lleva el descuento mayor (55 % / 32 %); conforme baja el precio el porcentaje sube poco a
# poco hasta 75 % / 52 % en el más barato. Más de 7.500: congelado en 55 % / 32 %. Mismo precio → mismo porcentaje.
# Redondeo hacia abajo de 100 en 100 (29-nov 09:05: «ponle que de 100 en 100»; antes de 50 en 50). Él eligió «los porcentajes» cuando su ejemplo (3.575) no cuadraba con el 55 %
# (7.500 × 55 % = 4.125 → 4.100).
# Cómo baja el porcentaje entre los dos extremos: parejo según el precio (en línea recta); el dueño lo confirmó el
# 29-nov: «cada perfume si tiene un precio distinto le corresponde un porcentaje proporcional».
# Extremo barato FIJO en 1.000 pesos (29-nov 09:05: «que comienze el mas barato desde 1000 pesos (no 669)»; antes era
# el perfume más barato encontrado). 1.000 o menos = 75 % / 52 % fijo, igual que arriba de 7.500 queda fijo.
#
# Cuentas EXACTAS: fracciones, nunca decimales de máquina (un 0,1 de error puede bajar 50 pesos un precio al redondear).
#
# Lee  datos/precio_tienda.csv  (lo escribe precio_tienda.py: precio antes en Liverpool, ~100 ml) y, para lo que
#      Liverpool no tiene, datos/precio_palacio.csv (precio_palacio.py: El Palacio de Hierro)
# Escribe ../precios.csv: «sin caja», «con caja», «ml», y para que el dueño lo vea: «precio tienda», «porcentaje con caja»,
# «porcentaje sin caja» (no «% sin caja»: la tienda lo leía como la columna del precio, 29-nov). No toca disponible, temporadas ni visible. Los que no tienen precio de tienda quedan como estaban
# y se listan al final.
# Uso: python -I calcular_precios.py [--probar]   (--probar: imprime sin escribir)
import csv, io, sys
from fractions import Fraction as F
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
TOPE = F(7500)
PISO = F(1000)    # de aquí para abajo 75 % / 52 % fijo
PASO = 100        # redondeo hacia abajo
CAJA_MIN, CAJA_MAX = F(55), F(75)
SUELTO_MIN, SUELTO_MAX = F(32), F(52)


def porcentajes(p, pmin=PISO):
    """(pct con caja, pct sin caja) exactos para un precio de tienda p."""
    p = min(F(p), TOPE)
    t = F(0) if TOPE == pmin else (p - pmin) / (TOPE - pmin)   # 0 en el más barato, 1 en 7.500 o más
    t = max(F(0), min(F(1), t))
    return CAJA_MAX - (CAJA_MAX - CAJA_MIN) * t, SUELTO_MAX - (SUELTO_MAX - SUELTO_MIN) * t


def abajo(x):
    return int((F(x) // PASO) * PASO)


def precios(p, pmin=PISO):
    pc, ps = porcentajes(p, pmin)
    return abajo(F(p) * pc / 100), abajo(F(p) * ps / 100), pc, ps


def pct_txt(f):
    return f'{float(f):.4f}'.rstrip('0').rstrip('.').replace('.', ',')


def main():
    sys.stdout.reconfigure(encoding="utf-8")   # la consola de Windows (cp1252) no imprime «→» y con -I se ignora PYTHONIOENCODING
    probar = '--probar' in sys.argv
    # Liverpool primero; Palacio de Hierro solo para lo que Liverpool no tiene (precio_palacio.py)
    tienda = {}
    for fuente in ['precio_tienda.csv', 'precio_palacio.csv']:
        if not (AQUI / fuente).exists():
            continue
        for r in csv.DictReader((AQUI / fuente).read_text(encoding='utf-8-sig').splitlines()):
            try:
                v = int(float(r['precio_tienda']))
            except (ValueError, TypeError, KeyError):
                continue
            if v > 0 and r['id'].strip() not in tienda:
                ml = str(r.get('ml') or '').strip()
                ml = int(float(ml)) if ml.replace('.', '', 1).isdigit() else 100
                # Menos de 30 ml no es un frasco del perfume sino un estuche de viaje: Chanel Chance salió a 2.730 por
                # «20 ml», que es el paquete de 3 × 20 ml (29-nov). Se deja para ponerle precio a mano.
                if ml < 30:
                    continue
                tienda[r['id'].strip()] = (v, ml)
    if not tienda:
        sys.exit('precio_tienda.csv no trae ningún precio: nada que calcular')
    pmin = PISO
    print(f'precio de tienda más barato encontrado: {min(v for v, _ in tienda.values())} pesos')

    ruta = RAIZ / 'precios.csv'
    crudo = ruta.read_bytes().decode('utf-8')
    bom = crudo.startswith('﻿')
    fin = '\r\n' if '\r\n' in crudo else '\n'
    filas = list(csv.reader(io.StringIO(crudo.lstrip('﻿'))))
    cab = filas[0]
    cab[:] = [{'% con caja': 'porcentaje con caja', '% sin caja': 'porcentaje sin caja'}.get(h, h) for h in cab]
    for nueva in ['ml', 'precio tienda', 'porcentaje con caja', 'porcentaje sin caja']:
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
        p, ml = tienda[i]
        con, sin, pc, ps = precios(p, pmin)
        antes = (f[k['sin caja']], f[k['con caja']])
        f[k['sin caja']], f[k['con caja']] = str(sin), str(con)
        f[k['ml']] = str(ml)
        f[k['precio tienda']] = str(p)
        f[k['porcentaje con caja']], f[k['porcentaje sin caja']] = pct_txt(pc), pct_txt(ps)
        cambiados += antes != (f[k['sin caja']], f[k['con caja']])

    print(f'extremo barato fijo: {pmin} pesos o menos (75 % / 52 %) · tope 7.500 (55 % / 32 %)')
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
