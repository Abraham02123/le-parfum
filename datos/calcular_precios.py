# Precios de la tienda a partir del precio PROMEDIO ENTRE TIENDAS (29-nov, regla del dueño).
#
# Precio de referencia (29-nov 12:40, sus palabras: «basate en un promedio entre tiendas departamentales, tiendas
# oficiales, amazon, mercado libre, supermercados. ya que es a los precios que la gente lo compra»; reparto final:
# «hazlo 65 departamentales y demas, 35 amazon y demas»):
#     65 % la tienda departamental: Liverpool (Palacio de Hierro DESCARTADO 29-nov 13:20: bloquea a los programas con
#           «prohibido» y el dueño dijo «si palacio no deja lo descartamos y solo liverpool»)
#   + 35 % Amazon (la mediana de sus anuncios del mismo perfume y tamaño)
#   PESO DE AMAZON SEGÚN SU PARECIDO CON LIVERPOOL (29-nov 16:15, sus palabras: «el precio de amazon (PARA CONSIDERARSE)
#   debe de costar entre un 90 - 50% el costo de liverpool … paulatino de 35 a 25% … si llegan a estar por debajo de un
#   50% ya no se consideran y se promedian solos los perfumes de liverpool»). Razón = Amazon ÷ Liverpool (mismo tamaño):
#     razón 0,90 o más (también si Amazon es más caro)  → Amazon 35 % · Liverpool 65 %
#     razón entre 0,50 y 0,90                           → Amazon baja en línea recta de 35 % a 25 % (Liverpool 65 → 75 %)
#     razón menor de 0,50                               → Amazon NO se considera: Liverpool 100 %
#   Motivo: un Amazon a menos de la mitad suele ser otro producto (el J'adore a 1.201 era un desodorante) o no original.
#   Si solo hay uno de los dos lados, ese lado vale el 100 %. Solo se promedia el MISMO tamaño (el de Liverpool; si no
#   lo tiene, el que encontró Amazon buscando 100 ml). Tienda oficial, Mercado Libre y supermercados bloquean a los programas o no
#   lo tienen: no entran (eligió «usar las que sí dejan», 29-nov).
# PERFUMES SIN AMAZON VÁLIDO: PROMEDIO POR GAMA (29-nov 16:40, sus palabras: «a todos los perfumes que no se encuentren
#   costos mayores a 50% de costo en amazon en comparacion a Liverpool… tomar en cuenta los que tienen las 2 fuentes…
#   sacamos un promedio por gama… dando un porcentaje de lo que lo vendemos nosotros a comparacion de liverpool, y ese
#   porcentaje se aplicara a los perfumes de esa gama que no tengan previo de referencia de amazon… las gamas son de 2000
#   para abajo, 2001 a 4000 y de 4001 en adelante»):
#     gama = según el precio de Liverpool: hasta 2.000 · 2.001 a 4.000 · 4.001 o más
#     base = los perfumes de precios.csv (visibles y archivados: son precios reales del mercado) con Liverpool y con un
#            Amazon que SÍ cuenta (peso > 0). Para cada uno, promedio ÷ Liverpool = cuánto queda frente a Liverpool.
#     factor de la gama = la media de esos cocientes (exacta, en fracciones)
#     a los que tienen Liverpool y NO tienen Amazon válido (no está, otro tamaño, o cuesta menos de la mitad):
#            promedio = Liverpool × factor de su gama; encima va la regla de precio (CAJA_PCT / SUELTO_PCT, mínimo y máximo en pesos; 29-nov 18:15).
#     una gama sin ningún perfume con las dos tiendas → factor 100 % (Liverpool solo, como antes).
#   Antes (16:15) esos perfumes usaban Liverpool al 100 %. Para volver: FACTOR_GAMA = False.
#   Columna «factor gama»: el factor de la gama de ese perfume (en todo el que tiene Liverpool); se APLICÓ si Amazon no
#   está o su «peso amazon» es 0. La página precios.html lo explica por perfume y en el cuadro de reglas.
# Redondeo (29-nov 12:40): de 50 en 50; si faltan 20 pesos o menos para el siguiente múltiplo se sube, si no se baja
# (su ejemplo: 1.680 → 1.700; 1.670 → 1.650). Reemplaza el «de 100 en 100 hacia abajo» de las 09:05.
#
# Regla (29-nov 14:05): con caja del 75 % (1.000 pesos o menos) al 40 % (6.500 o más); sin caja («suelto») del 45 %
# (1.000 o menos) al 25 % (6.000 o más; 20 % hasta las 17:30 del 29-nov, el dueño lo subió a 25 «para evitar el problema»). En medio baja en línea recta; arriba del tope queda fijo. Mismo precio → mismo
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
PISO = F(1000)    # solo como respaldo de la mediana; la regla de precio ya no lo usa (29-nov 18:15)
PASO = 50         # redondeo de 50 en 50
SUBE = 20         # si faltan 20 o menos para el siguiente múltiplo, se sube
AMZ_MAX, AMZ_MIN = F(35), F(25)          # peso de Amazon en % (29-nov 16:15)
RAZON_ALTA, RAZON_BAJA = F(9, 10), F(1, 2)   # Amazon ÷ Liverpool: 0,90 o más → 35 %; menos de 0,50 → fuera
FACTOR_GAMA = True                       # 29-nov 16:40: sin Amazon válido → Liverpool × promedio de su gama
TOPE_AMAZON_LIVERPOOL = True             # 29-nov 17:40: Amazon más caro que Liverpool cuenta como el precio de Liverpool
# 29-nov 17:40: una gama con pocos perfumes da un factor que baila (la de «hasta 2.000» tenía 8, con ±13 puntos de
# diferencia entre ellos). Cada gama necesita MIN_GAMA perfumes; si tiene menos, los que faltan se rellenan con el
# promedio de TODAS las gamas. Con 15 o más, su factor queda tal cual. Para volver: MIN_GAMA = 0.
MIN_GAMA = 15
GAMAS = [(2000, 'hasta 2.000'), (4000, '2.001 a 4.000'), (None, '4.001 o más')]


def gama(liv):
    """Nombre de la gama según el precio de Liverpool."""
    return next(n for tope, n in GAMAS if tope is None or liv <= tope)
# 29-nov 14:05, sus palabras: «que comienze de caja de 75 hasta 40% pero que el rango de 40% sea a partir de 6500 y de ahi
# estatico. y los de sin caja de 45 a 20 igual pero hasta 6000». Cada uno con su propio tope (antes los dos en 7.500;
# 13:20 era con caja 45-70 y sin caja 20-45; antes 55-75 y 28-48).
# 29-nov 18:15, orden del dueño: «el costo de cada perfume es de 280 para los sueltos y 350 de caja. como regla minimo
# tenemos que ganarle el doble … 550 el suelto (redondeando) y 700 de caja … no puede superar los 3500 de caja y suelto en
# 1750 el mas caro (que son apartir de precios de 7,000)». Meta informativa (no regla): promedio 4× el costo sin caja
# (1.120) y 6× con caja (2.100). Antes (14:05-18:15): con caja 75 %→40 % desde 6.500, sin caja 45 %→25 % desde 6.000,
# sin mínimo ni máximo en pesos. Ahora, en pesos y siempre subiendo:
#   con caja = lo menor entre el 85 % de la referencia y una recta que sube 250 pesos por cada 1.000 y llega a 3.500 en 7.000
#   sin caja = lo menor entre el 50 % de la referencia y una recta que sube 125 pesos por cada 1.000 y llega a 1.750 en 7.000
#   y nunca menos de 700 / 550 ni más de 3.500 / 1.750.
# Por qué no un porcentaje que baja en línea recta (lo de antes): el precio sube y luego BAJA; con 55 %→25 % el sin caja
# llegaba a 1.750 en 5.000, no en 7.000. Por qué 85 % / 250 y 50 % / 125: medido sobre los 187 visibles (116 con tienda
# + 71 estimados) dan 2.095 (5,99× el costo) y 1.116 (3,98×), la meta; y el cliente paga al menos 15 % menos que en la
# tienda. Con 90 % el promedio con caja pasaba de 6×. Para volver: copia en D:/tienda-copias/calcular_precios_*_antes_costo.py.
COSTO_CAJA, COSTO_SUELTO = 350, 280
MIN_CAJA, MIN_SUELTO = 700, 550           # el doble del costo, redondeado
MAX_CAJA, MAX_SUELTO = 3500, 1750         # desde una referencia de 7.000
DESDE_MAX = F(7000)
CAJA_PCT, CAJA_SUBE = F(85), F(250)       # % tope de la referencia · pesos que sube por cada 1.000 de referencia
SUELTO_PCT, SUELTO_SUBE = F(50), F(125)
# 29-nov 18:15: perfume sin ninguna tienda → referencia estimada = promedio de su marca, mezclado con la mediana
# general como si hubiera MEZCLA perfumes más de la mediana (una marca con 1 solo perfume no decide sola).
MEZCLA = 3


def un_precio(p, pct, sube, minimo, maximo):
    """Precio de venta para una referencia p: lo menor entre pct % de p y la recta que llega al máximo en DESDE_MAX."""
    recta = maximo - sube * (DESDE_MAX - F(p)) / 1000
    return min(maximo, max(minimo, redondear(min(F(p) * pct / 100, recta))))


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
    """(precio promedio exacto, ml, precio liverpool, palacio, amazon usados, peso de Amazon en %) o None."""
    ml = (liv or pal or amz or (None, None))[1]
    if ml is None:
        return None
    usa = lambda x: x[0] if x and x[1] == ml else None   # solo el mismo tamaño
    l, p, a = usa(liv), usa(pal), usa(amz)
    dep = [x for x in (l, p) if x]
    dep = F(sum(dep), len(dep)) if dep else None
    if dep is not None and a:
        peso = peso_amazon(F(a) / dep)
        # 29-nov 17:40: Amazon más caro que Liverpool NO sube la referencia (R.E.M.: Amazon 2.279 contra Liverpool 1.250
        # subía el promedio a 1.610; casi siempre es un revendedor o otro tamaño). Se cuenta como si costara lo de Liverpool.
        # La columna «precio amazon» sigue mostrando el precio real. Para volver: TOPE_AMAZON_LIVERPOOL = False.
        a_ref = min(F(a), dep) if TOPE_AMAZON_LIVERPOOL else F(a)
        ref = (100 - peso) / 100 * dep + peso / 100 * a_ref
    else:
        peso = F(100) if dep is None else F(0)
        ref = F(dep if dep is not None else a)
    return ref, ml, l, p, a, peso


def peso_amazon(razon):
    """Peso de Amazon (en %) según cuánto cuesta respecto a Liverpool. Regla del dueño 29-nov 16:15."""
    if razon >= RAZON_ALTA: return AMZ_MAX
    if razon < RAZON_BAJA: return F(0)
    return AMZ_MIN + (AMZ_MAX - AMZ_MIN) * (razon - RAZON_BAJA) / (RAZON_ALTA - RAZON_BAJA)


def precios(p, pmin=PISO):
    """(con caja, sin caja, % con caja, % sin caja). Si el mínimo o el máximo en pesos mandan, el % que se escribe es
    el que de verdad queda (precio ÷ referencia), para que la página no lo marque como «no sigue la regla»."""
    con = un_precio(p, CAJA_PCT, CAJA_SUBE, MIN_CAJA, MAX_CAJA)
    sin = un_precio(p, SUELTO_PCT, SUELTO_SUBE, MIN_SUELTO, MAX_SUELTO)
    return con, sin, F(con * 100) / F(p), F(sin * 100) / F(p)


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
    for nueva in ['ml', 'precio promedio', 'porcentaje con caja', 'porcentaje sin caja', 'precio liverpool', 'precio amazon', 'peso amazon']:
        if nueva not in cab:
            cab.append(nueva)
    # 29-nov 16:50: de dónde sale el precio de Liverpool, para comprobarlo desde la página: su enlace y si es un ESTUCHE
    # de regalo (Liverpool no vende el frasco solo; lo pone datos/liverpool_estuches.py).
    for nueva in ['factor gama', 'liverpool estuche', 'url liverpool', 'vendedor liverpool', 'referencia estimada', 'estimado de']:
        if nueva not in cab:
            cab.append(nueva)
    info_liv = {r['id'].strip(): r for r in csv.DictReader((AQUI / 'precio_tienda.csv').read_text(encoding='utf-8-sig').splitlines())}
    k = {h: i for i, h in enumerate(cab)}
    sin_precio, cambiados, perdidos, detalle = [], 0, [], []
    # Factor por gama (29-nov 16:40): media de promedio ÷ Liverpool entre los perfumes de este archivo con las dos tiendas.
    ids = {f[k['id']].strip() for f in filas[1:] if len(f) > k['id']}
    base = {}
    for i, (ref, ml, l, pa, a, peso) in tienda.items():
        if i in ids and l and a and peso > 0:
            base.setdefault(gama(l), []).append(ref / l)
    todos = [x for v in base.values() for x in v]
    general = sum(todos, F(0)) / len(todos) if todos else F(1)
    def suavizar(v):
        faltan = max(0, MIN_GAMA - len(v))
        return (sum(v, F(0)) + faltan * general) / (len(v) + faltan) if (v or faltan) else F(1)
    factor = {n: (suavizar(base.get(n, [])) if FACTOR_GAMA else F(1)) for _, n in GAMAS}
    aplicados = {n: 0 for _, n in GAMAS}
    # Referencia final de cada perfume con tienda (la misma que usa el bucle de abajo), para estimar los que no tienen.
    def final(i):
        ref, ml, l, pa, a, peso = tienda[i]
        return l * factor[gama(l)] if l and not (a and peso > 0) else ref
    por_marca = {}
    for f in filas[1:]:
        i = f[k['id']].strip() if len(f) > k['id'] else ''
        if i in tienda:
            por_marca.setdefault(f[k['marca']].strip().lower(), []).append(final(i))
    todas = sorted(x for v in por_marca.values() for x in v)
    mediana = todas[len(todas) // 2] if todas else PISO
    def estimar(marca):
        v = por_marca.get(marca.strip().lower(), [])
        return (sum(v, F(0)) + MEZCLA * mediana) / (len(v) + MEZCLA), len(v)
    estimados = []
    for f in filas[1:]:
        if not any(x.strip() for x in f):
            continue
        f += [''] * (len(cab) - len(f))
        i = f[k['id']].strip()
        if i not in tienda:
            sin_precio.append(f"{i} {f[k['marca']]} {f[k['nombre']]}")
            if not f[k['ml']].strip():
                f[k['ml']] = '100'
            # 29-nov 16:20: si ya no hay referencia (p. ej. el Amazon era otro producto), se borran los datos de tienda
            # viejos para que la página lo muestre en ámbar («sin referencia») en vez de un promedio que ya no vale.
            # El precio de venta queda como estaba: lo revisa el dueño a mano.
            if f[k['precio promedio']].strip():
                perdidos.append(f"{i} {f[k['marca']]} {f[k['nombre']]} · visible {f[k['visible']]} · con caja {f[k['con caja']]} · promedio viejo {f[k['precio promedio']]}")
            for c in ('precio promedio', 'precio liverpool', 'precio amazon', 'peso amazon', 'porcentaje con caja', 'porcentaje sin caja', 'factor gama', 'liverpool estuche', 'url liverpool', 'vendedor liverpool'):
                f[k[c]] = ''
            # 29-nov 18:15 (orden del dueño: «busques promediar para llenar los huecos que faltan»): antes el precio quedaba
            # el viejo (escalones 1.850/850, 1.950/950, 2.500/1.450). Ahora sale de la referencia estimada de su marca. La
            # columna «precio promedio» sigue vacía: la página lo marca como ESTIMADO, no como precio de tienda.
            est, n = estimar(f[k['marca']])
            con, sin, pc, ps = precios(est, pmin)
            antes = (f[k['sin caja']], f[k['con caja']])
            f[k['sin caja']], f[k['con caja']] = str(sin), str(con)
            f[k['porcentaje con caja']], f[k['porcentaje sin caja']] = pct_txt(pc), pct_txt(ps)
            f[k['referencia estimada']] = str(round(float(est)))
            f[k['estimado de']] = f"{n} perfume{'s' if n > 1 else ''} de {f[k['marca']].strip()}" if n else 'ninguno de su marca'
            if antes != (f[k['sin caja']], f[k['con caja']]):
                cambiados += 1
            estimados.append(f"{i} {f[k['marca']]} {f[k['nombre']]} ({f[k['visible']]}) · ref estimada {round(float(est))} ({f[k['estimado de']]}) · con caja {antes[1]}→{con} · sin caja {antes[0]}→{sin}")
            continue
        f[k['referencia estimada']] = f[k['estimado de']] = ''
        ref, ml, l, pa, a, peso = tienda[i]
        f[k['factor gama']] = pct_txt(factor[gama(l)] * 100) if l else ''
        il = info_liv.get(i, {}) if l else {}
        f[k['liverpool estuche']] = 'si' if 'estuche' in (il.get('duda') or '') else ''
        f[k['url liverpool']] = il.get('url') or ''
        # 29-nov 17:40: «otro» = el precio es de un vendedor de fuera dentro de la página de Liverpool, no de Liverpool.
        f[k['vendedor liverpool']] = 'otro' if (il.get('vende_liverpool') or '').strip() == 'no' else ''
        if l and not (a and peso > 0):   # Liverpool sin Amazon que cuente → Liverpool × factor de su gama
            ref = l * factor[gama(l)]
            aplicados[gama(l)] += 1
        p = ref
        con, sin, pc, ps = precios(p, pmin)
        antes = (f[k['sin caja']], f[k['con caja']])
        f[k['sin caja']], f[k['con caja']] = str(sin), str(con)
        f[k['ml']] = str(ml)
        f[k['precio promedio']] = str(round(float(p)))
        f[k['precio liverpool']], f[k['precio amazon']] = (str(x or '') for x in (l, a))
        f[k['peso amazon']] = pct_txt(peso) if a else ''   # 0 = Amazon descartado por costar menos de la mitad
        f[k['porcentaje con caja']], f[k['porcentaje sin caja']] = pct_txt(pc), pct_txt(ps)
        if antes != (f[k['sin caja']], f[k['con caja']]):
            cambiados += 1
            detalle.append(f"{i} {f[k['marca']]} {f[k['nombre']]} ({f[k['visible']]}) · con caja {antes[1]}→{con} · sin caja {antes[0]}→{sin} · liv {l or '-'} amz {a or '-'} peso amz {pct_txt(peso)}" + (f" · gama {gama(l)} × {pct_txt(factor[gama(l)] * 100)} %" if l and not (a and peso > 0) else ''))

    print(f'con caja: lo menor entre {pct_txt(CAJA_PCT)} % y +{CAJA_SUBE} por 1.000 hasta {MAX_CAJA} en {DESDE_MAX} · sin caja: {pct_txt(SUELTO_PCT)} % y +{SUELTO_SUBE} hasta {MAX_SUELTO} · mínimo {MIN_CAJA}/{MIN_SUELTO}')
    print(f'sin tienda, estimados por su marca: {len(estimados)} (mediana general {round(float(mediana))}, mezcla {MEZCLA})')
    pesos = [v[5] for v in tienda.values() if v[2] and v[4]]
    print(f'Amazon y Liverpool juntos: {len(pesos)} · Amazon 35 %: {sum(x == AMZ_MAX for x in pesos)} · entre 25 y 35 %: {sum(0 < x < AMZ_MAX for x in pesos)} · descartado (<50 %): {sum(x == 0 for x in pesos)}')
    for _, n in GAMAS:
        print(f'  gama {n:>13}: {len(base.get(n, []))} con las dos tiendas (mínimo {MIN_GAMA}; general {pct_txt(general * 100)} %) · factor {pct_txt(factor[n] * 100)} % de Liverpool · aplicado a {aplicados[n]}')
    print(f'con precio de tienda: {len(tienda)} · precios que cambian: {cambiados} · sin precio de tienda: {len(sin_precio)}')
    for ej in [500, 1000, 2000, 3000, 4000, 5000, 6000, 7500, 9000]:
        con, sin, pc, ps = precios(ej, pmin)
        print(f'  tienda {int(ej):>6} → con caja {con:>5} ({pct_txt(pc)} %) · sin caja {sin:>5} ({pct_txt(ps)} %)')
    print(f'perdieron la referencia (quedan en ámbar, precio sin tocar): {len(perdidos)}')
    if probar:
        for x in perdidos: print('  SIN REF', x)
        for x in detalle: print('  CAMBIA', x)
        for x in estimados: print('  ESTIMA', x)
        return
    out = io.StringIO()
    csv.writer(out, lineterminator=fin).writerows([cab] + filas[1:])
    ruta.write_bytes((('﻿' if bom else '') + out.getvalue()).encode('utf-8'))
    (AQUI / 'sin_precio_tienda.txt').write_text('\n'.join(sin_precio) + '\n', encoding='utf-8')
    print('escrito', ruta, '· lista de los que faltan: datos/sin_precio_tienda.txt')


if __name__ == '__main__':
    main()
