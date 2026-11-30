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
#            Amazon que SÍ cuenta (peso > 0). Para cada uno: su precio de VENTA (regla base sobre el promedio ponderado)
#            ÷ Liverpool = a qué porcentaje de Liverpool lo vendemos (con caja y sin caja, aparte).
#     % de venta de la gama = la media de esos cocientes (exacta, en fracciones); con menos de MIN_GAMA perfumes se
#            rellena con el promedio de todas las gamas.
#     a los que tienen Liverpool y NO tienen Amazon válido (no está, otro tamaño, o cuesta menos de la mitad):
#            precio = Liverpool × % de venta de su gama (sin otra regla encima), dentro del mínimo y máximo en pesos.
#     a los que no tienen ninguna tienda: precio de tienda estimado por su marca × % de venta de su gama.
#   Corregido 29-nov 18:52: de 16:40 a 18:52 el promedio de la gama se aplicaba a la referencia y encima la regla de
#   porcentajes (no era lo pedido). Copia anterior: D:/tienda-copias/calcular_precios_20261129_1852_antes_gama_venta.py.
#   Columnas «factor gama» (con caja) y «factor gama sin caja»: el % de venta de la gama de ese perfume (en todo el que
#   tiene Liverpool); se APLICÓ si Amazon no está o su «peso amazon» es 0. La página precios.html lo explica.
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
PISO = F(1000)    # la regla base empieza aquí (75 % / 45 %) y el % de gama suavizado también parte de aquí (29-nov 19:15)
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
# 29-nov 19:10, decisión del dueño («suavizar entre gamas»): con un % fijo por gama, Liverpool 4.000 → 2.450 con caja y
# 4.001 → 1.850 (600 menos por 1 peso más; 1.408 parejas invertidas). Ahora el % de cada gama vale EXACTO en su ancla
# (la mediana del precio Liverpool de sus perfumes con las dos tiendas) y entre anclas cambia parejo; por debajo de la
# primera y por encima de la última queda fijo. Para volver al % fijo por gama: SUAVIZAR_GAMAS = False.
SUAVIZAR_GAMAS = True
# 29-nov 19:40, orden del dueño: «mejor solo precio Liverpool (ignora lo de amazon, pero dejalo como info para futuros
# cambios y dejalo en la pagina el costo de amazon, pero que el calculo no se base en eso, es el 100% liverpool, y
# precio de venta el que acordamos 50 -75 y el de sin caja [45 → 25]». Con SOLO_LIVERPOOL = True:
#   - con Liverpool: precio = regla base (75→50 % con caja, 45→25 % sin caja, de 1.000 a 7.000) sobre Liverpool tal cual.
#     Ni peso de Amazon ni % de gama: las gamas quedan sin usar (FACTOR_GAMA/SUAVIZAR_GAMAS no se aplican).
#   - Amazon se sigue guardando en «precio amazon» y la página lo muestra, pero NO entra en la cuenta.
#   - sin Liverpool (solo Amazon o ninguna tienda): precio estimado = promedio de Liverpool de su marca (mezclado con la
#     mediana general) con la regla base encima.
# Para volver a la lógica anterior (Amazon ponderado + gamas): SOLO_LIVERPOOL = False.
# Copia previa: D:/tienda-copias/calcular_precios_20261129_1941_antes_solo_liverpool.py
SOLO_LIVERPOOL = True
# 29-nov 21:53, orden del dueño: «utiliza esta lista de precios para los que no tienen precios liverpool y faltan en
# general». Trajo el precio de otras tiendas (Sears, Coppel, Sanborns, Suburbia, Bodega Aurrera…) para los 325 sin
# Liverpool; datos/precio_otras_tiendas.py la pasa a datos/precio_otras_tiendas.csv. ANTES: todo perfume sin Liverpool
# salía estimado por el promedio de Liverpool de su marca. AHORA: si la lista trae su precio, ese precio es la referencia
# (regla base encima, igual que Liverpool); solo los que la lista da por «no disponible» siguen estimados por marca, y
# ese promedio de marca ya cuenta también los precios de la lista (MARCA_CON_OTRAS). Liverpool sigue mandando siempre.
# Para volver: USAR_OTRAS_TIENDAS = False (y MARCA_CON_OTRAS = False). Copia previa en D:/tienda-copias/*_antes_otras_tiendas*.
USAR_OTRAS_TIENDAS = True
MARCA_CON_OTRAS = True
# 30-nov 16:20, orden del dueño: «actualiza los precios de la base de datos (no toques los que ya se han modificado y
# tienen precios reales…) aquí están los reales y aproximados». Trajo un Excel con las 8.869 fragancias de sus 131 marcas
# (Catalogo_Transparente_Reales_vs_Aproximados_131_Marcas.xlsx), pasado a datos/precio_lista_131_marcas.csv:
#   - «real» (525, catálogo de una tienda de México): cuenta como la lista de otras tiendas → es la referencia, regla
#     base encima. Liverpool y la lista del 29-nov siguen mandando sobre ella.
#   - «aproximado» (8.344, tabulador de su marca × factor de concentración): reemplaza a la estimación por promedio de
#     marca de los que no tienen ninguna tienda.
# ANTES: sin tienda → promedio de Liverpool de su marca. Para volver: USAR_LISTA_131 = False
# (copia previa: D:/tienda-copias/calcular_precios_20261130_antes_lista_131.py).
USAR_LISTA_131 = True
PROTEGER_EXHIBIDOS = True   # 30-nov: el recálculo nunca toca los perfumes con visible = si (ver el final de main)
ANCLA_SIN_DATOS = {'hasta 2.000': 1500, '2.001 a 4.000': 3000, '4.001 o más': 5500}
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
#   (18:15-18:52) con caja = lo menor entre 85 % y una recta de +250 por 1.000; sin caja = 50 % y +125. RETIRADO 18:52.
# 29-nov 18:52, orden del dueño: «recupera las reglas anteriores 50 - 75% y 25 a 45 … esas son bases». Vuelve el
# porcentaje que baja en línea recta desde 1.000 pesos de referencia hasta 7.000:
#   con caja 75 % → 50 %   ·   sin caja 45 % → 25 %   (de 7.000 para arriba, fijo; 7.000 × 50 % = 3.500 y × 25 % = 1.750,
#   justo el máximo de su regla de costo). Mínimo 700 / 550 y máximo 3.500 / 1.750 siguen (regla de costo de 18:15).
# Por qué hasta 7.000 y no 6.500/6.000 (la regla de 14:05): así el porcentaje más bajo cae exactamente en el máximo en pesos
# que él fijó; con 40 % desde 6.500 el con caja quedaba en 2.600, por debajo de su máximo de 3.500.
# El precio siempre sube al subir la referencia (comprobado de 10 en 10 pesos hasta 9.000, error TIENDA_CURVA_SUBE_Y_BAJA).
# Para volver a la regla de 18:15: D:/tienda-copias/calcular_precios_20261129_1852_antes_gama_venta.py.
COSTO_CAJA, COSTO_SUELTO = 350, 280
MIN_CAJA, MIN_SUELTO = 700, 550           # el doble del costo, redondeado
# 29-nov 20:06, orden del dueño: «baja el porcentaje de ambos en un 5%. seria caja 70 a 45, y 40% a 25%». El máximo
# con caja sigue siendo «lo que da 7.000»: 7.000 × 45 % = 3.150 (antes 3.500). Sin caja abajo queda 25 % (lo dijo así): 1.750.
# Para volver: 75/50, 45/25 y MAX_CAJA 3500 (copia D:/tienda-copias/calcular_precios_*_antes_70_40.py).
MAX_CAJA, MAX_SUELTO = 3150, 1750         # desde una referencia de 7.000
DESDE_MAX = F(7000)
CAJA_ALTO, CAJA_BAJO = F(70), F(45)       # % en 1.000 o menos · % en 7.000 o más
SUELTO_ALTO, SUELTO_BAJO = F(40), F(25)
# 29-nov 18:15: perfume sin ninguna tienda → referencia estimada = promedio de su marca, mezclado con la mediana
# general como si hubiera MEZCLA perfumes más de la mediana (una marca con 1 solo perfume no decide sola).
MEZCLA = 3


def un_precio(p, alto, bajo, minimo, maximo):
    """Precio de venta para una referencia p: alto % en 1.000 o menos, bajando en línea recta hasta bajo % en 7.000."""
    t = max(F(0), min(F(1), (F(p) - PISO) / (DESDE_MAX - PISO)))
    return min(maximo, max(minimo, redondear(F(p) * (alto - (alto - bajo) * t) / 100)))


def tope(x, minimo, maximo):
    """Precio redondeado dentro del mínimo y el máximo en pesos."""
    return min(maximo, max(minimo, redondear(x)))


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
    con = un_precio(p, CAJA_ALTO, CAJA_BAJO, MIN_CAJA, MAX_CAJA)
    sin = un_precio(p, SUELTO_ALTO, SUELTO_BAJO, MIN_SUELTO, MAX_SUELTO)
    return con, sin, F(con * 100) / F(p), F(sin * 100) / F(p)


def pct_txt(f):
    return f'{float(f):.4f}'.rstrip('0').rstrip('.').replace('.', ',')


def estimador_por_marca(ruta_csv):
    """Referencia estimada de un perfume SIN Liverpool ni otra tienda: la MISMA cuenta que hace main() (promedio de los
    Liverpool y de las otras tiendas de su marca en precios.csv, mezclado MEZCLA veces con la mediana de todos).
    30-nov 17:30: la usa armar_catalogo.py para que el buscador («Agregar» en precios.html) traiga ya el precio de la
    regla y no el escalón viejo. Comprobada contra main() con perfumes de prueba (Versace, Lattafa, Creed y una marca
    sin ninguno): misma referencia y mismo precio."""
    otras = {}
    if USAR_OTRAS_TIENDAS and (AQUI / 'precio_otras_tiendas.csv').exists():
        for r in csv.DictReader((AQUI / 'precio_otras_tiendas.csv').read_text(encoding='utf-8-sig').splitlines()):
            if (r.get('precio_otra') or '').strip():
                otras[r['id'].strip()] = int(float(r['precio_otra']))
    if USAR_LISTA_131 and (AQUI / 'precio_lista_131_marcas.csv').exists():
        for r in csv.DictReader((AQUI / 'precio_lista_131_marcas.csv').read_text(encoding='utf-8-sig').splitlines()):
            if r['tipo'].strip() == 'real' and r['id'].strip() not in otras:
                otras[r['id'].strip()] = int(round(float(r['precio'])))
    pm = {}
    for r in csv.DictReader(Path(ruta_csv).read_text(encoding='utf-8-sig').splitlines()):
        i, m = (r.get('id') or '').strip(), (r.get('marca') or '').strip().lower()
        if (r.get('precio liverpool') or '').strip():
            pm.setdefault(m, []).append(F(r['precio liverpool']))
        elif MARCA_CON_OTRAS and i in otras:
            pm.setdefault(m, []).append(F(otras[i]))
    todas = sorted(x for v in pm.values() for x in v)
    mediana = todas[len(todas) // 2] if todas else PISO
    def estimar(marca):
        v = pm.get(str(marca).strip().lower(), [])
        return (sum(v, F(0)) + MEZCLA * mediana) / (len(v) + MEZCLA)
    return estimar, otras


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
    otras = {}
    if USAR_OTRAS_TIENDAS and (AQUI / 'precio_otras_tiendas.csv').exists():
        for r in csv.DictReader((AQUI / 'precio_otras_tiendas.csv').read_text(encoding='utf-8-sig').splitlines()):
            if (r.get('precio_otra') or '').strip():
                otras[r['id'].strip()] = (int(float(r['precio_otra'])), r['tienda_otra'].strip(), (r.get('nota') or '').strip())
    print(f'lista de otras tiendas del dueño: {len(otras)} con precio')
    aprox = {}
    if USAR_LISTA_131 and (AQUI / 'precio_lista_131_marcas.csv').exists():
        n_real = 0
        for r in csv.DictReader((AQUI / 'precio_lista_131_marcas.csv').read_text(encoding='utf-8-sig').splitlines()):
            i, p, tipo = r['id'].strip(), int(round(float(r['precio']))), r['tipo'].strip()
            if tipo == 'real' and i not in otras:
                otras[i] = (p, r['tienda'].strip(), 'lista 131 marcas 30-nov'); n_real += 1
            elif tipo == 'aproximado':
                aprox[i] = p
        print(f'lista de 131 marcas (30-nov): {n_real} reales nuevos · {len(aprox)} aproximados')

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
    for nueva in ['factor gama', 'factor gama sin caja', 'ancla gama', 'liverpool estuche', 'url liverpool', 'vendedor liverpool', 'referencia estimada', 'estimado de', 'precio otra tienda', 'otra tienda']:
        if nueva not in cab:
            cab.append(nueva)
    info_liv = {r['id'].strip(): r for r in csv.DictReader((AQUI / 'precio_tienda.csv').read_text(encoding='utf-8-sig').splitlines())}
    k = {h: i for i, h in enumerate(cab)}
    sin_precio, cambiados, perdidos, detalle = [], 0, [], []
    # Porcentaje de VENTA por gama (29-nov 18:52, corrige la versión de 16:40). Sus palabras: «a los que no tienen precio
    # de amazon, se analice el porcentaje promedio que se vende en conjunto de la gama (por ejemplo entre 2,000 y 3,000 en
    # promedio juntando los que tienen 2 datos, se venden en un 65% del precio original de liverpool), entonces se le
    # aplica el 65% a lo que entra en esa gama». Antes (16:40-18:52) el promedio de la gama se aplicaba a la REFERENCIA
    # (Liverpool × 85 % aprox.) y encima se ponía la regla de porcentajes: eso no es lo que pidió. Ahora:
    #   1. perfumes con las dos tiendas: su precio de venta sale de la regla base (75→50 % / 45→25 %) sobre el promedio
    #      ponderado Liverpool-Amazon; de ahí su porcentaje de venta = precio ÷ Liverpool (con caja y sin caja aparte).
    #   2. por gama (precio de Liverpool), la media de esos porcentajes.
    #   3. perfume con Liverpool y sin Amazon que cuente: precio = Liverpool × ese porcentaje de su gama.
    ids = {f[k['id']].strip() for f in filas[1:] if len(f) > k['id']}
    base_con, base_sin, base_liv = {}, {}, {}
    for i, (ref, ml, l, pa, a, peso) in tienda.items():
        if i in ids and l and a and peso > 0:
            con, sin, _, _ = precios(ref)
            base_con.setdefault(gama(l), []).append(F(con) / l)
            base_sin.setdefault(gama(l), []).append(F(sin) / l)
            base_liv.setdefault(gama(l), []).append(F(l))
    def factores(base):
        todos = [x for v in base.values() for x in v]
        general = sum(todos, F(0)) / len(todos) if todos else F(1)
        def suavizar(v):
            faltan = max(0, MIN_GAMA - len(v))
            return (sum(v, F(0)) + faltan * general) / (len(v) + faltan)
        return {n: suavizar(base.get(n, [])) for _, n in GAMAS}, general
    factor_con, general_con = factores(base_con)
    factor_sin, general_sin = factores(base_sin)
    aplicados = {n: 0 for _, n in GAMAS}
    def mediana_f(v):
        v = sorted(v)
        return (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2
    ancla = {n: mediana_f(base_liv[n]) if base_liv.get(n) else F(ANCLA_SIN_DATOS[n]) for _, n in GAMAS}
    def pct_de(l, factor, alto, bajo):
        """% de venta para un precio Liverpool. 29-nov 19:15 (orden del dueño: «como el porcentaje paulatino… nunca un
        mismo porcentaje»): puntos fijos = la regla base en 1.000 (alto) y en 7.000 (bajo) + el % de cada gama en su ancla;
        entre puntos cambia parejo; debajo de 1.000 sigue la misma pendiente (el mínimo 700/550 manda); arriba de 7.000
        el máximo 3.500/1.750 manda (el % sigue bajando porque el precio queda fijo)."""
        if not SUAVIZAR_GAMAS:
            return factor[gama(l)]
        pts = [(PISO, alto / 100)] + sorted((ancla[n], factor[n]) for _, n in GAMAS if PISO < ancla[n] < DESDE_MAX) + [(DESDE_MAX, bajo / 100)]
        l = F(l)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if l <= x1:
                return y0 + (y1 - y0) * (l - x0) / (x1 - x0)
        return pts[-1][1]
    def sin_bajar(l, factor, alto, bajo):
        """Liverpool × % suavizado, pero nunca menos que lo que da un Liverpool más barato (el % puede caer tan rápido
        entre anclas que el precio bajaría: sin caja entre 4.000 y 4.890). Exacto: en cada tramo el precio es una
        parábola; se toma el máximo entre los extremos y el vértice hasta l. Ahí donde se sostiene, el % sigue bajando."""
        l = F(l)
        if not SUAVIZAR_GAMAS:
            return l * pct_de(l, factor, alto, bajo)
        xs = [F(0), PISO] + sorted(ancla[n] for _, n in GAMAS if PISO < ancla[n] < DESDE_MAX) + [DESDE_MAX]
        cand = [l * pct_de(l, factor, alto, bajo)]
        for x0, x1 in zip(xs, xs[1:]):
            if x0 >= l:
                break
            hasta = min(l, x1)
            y0, y1 = pct_de(max(x0, F(1)), factor, alto, bajo), pct_de(x1, factor, alto, bajo)
            cand.append(hasta * pct_de(hasta, factor, alto, bajo))
            if x0 > 0 and x1 > x0:
                sl = (y1 - y0) / (x1 - x0)
                if sl < 0:
                    v = (sl * x0 - y0) / (2 * sl)
                    if x0 < v < hasta:
                        cand.append(v * pct_de(v, factor, alto, bajo))
        return max(cand)
    def por_gama(l):
        """(con caja, sin caja) para un precio de Liverpool sin Amazon que cuente: Liverpool × % de venta suavizado."""
        return (tope(sin_bajar(l, factor_con, CAJA_ALTO, CAJA_BAJO), MIN_CAJA, MAX_CAJA),
                tope(sin_bajar(l, factor_sin, SUELTO_ALTO, SUELTO_BAJO), MIN_SUELTO, MAX_SUELTO))
    # Precio de tienda de cada perfume para estimar los que no tienen ninguna: Liverpool si lo tiene; si no, Amazon.
    def final(i):
        ref, ml, l, pa, a, peso = tienda[i]
        return F(l) if l else ref
    def sin_liverpool(i):
        """SOLO_LIVERPOOL: un perfume sin precio de Liverpool se estima por su marca (Amazon solo queda como dato)."""
        return i not in tienda or (SOLO_LIVERPOOL and not tienda[i][2])
    por_marca = {}
    for f in filas[1:]:
        i = f[k['id']].strip() if len(f) > k['id'] else ''
        if not sin_liverpool(i) if SOLO_LIVERPOOL else i in tienda:
            por_marca.setdefault(f[k['marca']].strip().lower(), []).append(final(i))
        elif MARCA_CON_OTRAS and i in otras:
            por_marca.setdefault(f[k['marca']].strip().lower(), []).append(F(otras[i][0]))
    todas = sorted(x for v in por_marca.values() for x in v)
    mediana = todas[len(todas) // 2] if todas else PISO
    def estimar(marca):
        v = por_marca.get(marca.strip().lower(), [])
        return (sum(v, F(0)) + MEZCLA * mediana) / (len(v) + MEZCLA), len(v)
    estimados, usadas_otras = [], []
    for f in filas[1:]:
        if not any(x.strip() for x in f):
            continue
        f += [''] * (len(cab) - len(f))
        i = f[k['id']].strip()
        if sin_liverpool(i):
            sin_precio.append(f"{i} {f[k['marca']]} {f[k['nombre']]}")
            if not f[k['ml']].strip():
                f[k['ml']] = '100'
            # 29-nov 16:20: si ya no hay referencia (p. ej. el Amazon era otro producto), se borran los datos de tienda
            # viejos para que la página lo muestre en ámbar («sin referencia») en vez de un promedio que ya no vale.
            # El precio de venta queda como estaba: lo revisa el dueño a mano.
            if f[k['precio promedio']].strip():
                if i not in tienda: perdidos.append(f"{i} {f[k['marca']]} {f[k['nombre']]} · visible {f[k['visible']]} · con caja {f[k['con caja']]} · promedio viejo {f[k['precio promedio']]}")
            for c in ('precio promedio', 'precio liverpool', 'precio amazon', 'peso amazon', 'porcentaje con caja', 'porcentaje sin caja', 'factor gama', 'factor gama sin caja', 'ancla gama', 'liverpool estuche', 'url liverpool', 'vendedor liverpool'):
                f[k[c]] = ''
            # 29-nov 18:15 (orden del dueño: «busques promediar para llenar los huecos que faltan»): antes el precio quedaba
            # el viejo (escalones 1.850/850, 1.950/950, 2.500/1.450). Ahora sale de la referencia estimada de su marca. La
            # columna «precio promedio» sigue vacía: la página lo marca como ESTIMADO, no como precio de tienda.
            # 18:52: la estimación es un precio «de tienda» (promedio de su marca); encima va el % de venta de su gama,
            # igual que un perfume con Liverpool solo (orden: «para los que les falta info, te basas del porcentaje
            # del promedio que se le baja a la gama»).
            if i in tienda:   # solo Amazon: su precio se deja a la vista como dato, no entra en la cuenta (19:40)
                f[k['precio amazon']] = str(tienda[i][4] or '')
                f[k['ml']] = str(tienda[i][1])
            f[k['precio otra tienda']] = f[k['otra tienda']] = ''
            if SOLO_LIVERPOOL and i in otras:   # 21:53: precio de otra tienda de la lista del dueño → es la referencia
                po, ti, nota = otras[i]
                con, sin, pc, ps = precios(F(po), pmin)
                antes = (f[k['sin caja']], f[k['con caja']])
                f[k['sin caja']], f[k['con caja']] = str(sin), str(con)
                f[k['porcentaje con caja']], f[k['porcentaje sin caja']] = pct_txt(pc), pct_txt(ps)
                f[k['precio promedio']] = f[k['precio otra tienda']] = str(po)
                f[k['otra tienda']] = ti + (f' ({nota})' if nota else '')
                f[k['referencia estimada']] = f[k['estimado de']] = ''
                if antes != (f[k['sin caja']], f[k['con caja']]):
                    cambiados += 1
                usadas_otras.append(f"{i} {f[k['marca']]} {f[k['nombre']]} ({f[k['visible']]}) · {ti} {po} · con caja {antes[1]}→{con} · sin caja {antes[0]}→{sin}")
                continue
            est, n = (F(aprox[i]), -1) if i in aprox else estimar(f[k['marca']])
            if SOLO_LIVERPOOL:
                con, sin, pc, ps = precios(est, pmin)
            else:
                con, sin = por_gama(est)
                pc, ps = F(con * 100) / est, F(sin * 100) / est
            antes = (f[k['sin caja']], f[k['con caja']])
            f[k['sin caja']], f[k['con caja']] = str(sin), str(con)
            f[k['porcentaje con caja']], f[k['porcentaje sin caja']] = pct_txt(pc), pct_txt(ps)
            f[k['referencia estimada']] = str(round(float(est)))
            f[k['estimado de']] = ('aproximado lista 30-nov' if n == -1 else
                                   f"{n} perfume{'s' if n > 1 else ''} de {f[k['marca']].strip()}" if n else 'ninguno de su marca')
            if antes != (f[k['sin caja']], f[k['con caja']]):
                cambiados += 1
            estimados.append(f"{i} {f[k['marca']]} {f[k['nombre']]} ({f[k['visible']]}) · ref estimada {round(float(est))} ({f[k['estimado de']]}) · con caja {antes[1]}→{con} · sin caja {antes[0]}→{sin}")
            continue
        f[k['referencia estimada']] = f[k['estimado de']] = f[k['precio otra tienda']] = f[k['otra tienda']] = ''
        ref, ml, l, pa, a, peso = tienda[i]
        usa_gama = l and not SOLO_LIVERPOOL
        f[k['factor gama']] = pct_txt(factor_con[gama(l)] * 100) if usa_gama else ''
        f[k['factor gama sin caja']] = pct_txt(factor_sin[gama(l)] * 100) if usa_gama else ''
        f[k['ancla gama']] = str(round(float(ancla[gama(l)]))) if usa_gama else ''
        il = info_liv.get(i, {}) if l else {}
        f[k['liverpool estuche']] = 'si' if 'estuche' in (il.get('duda') or '') else ''
        f[k['url liverpool']] = il.get('url') or ''
        # 29-nov 17:40: «otro» = el precio es de un vendedor de fuera dentro de la página de Liverpool, no de Liverpool.
        f[k['vendedor liverpool']] = 'otro' if (il.get('vende_liverpool') or '').strip() == 'no' else ''
        if SOLO_LIVERPOOL:               # 19:40: 100 % Liverpool, regla base encima; Amazon solo como dato
            p = F(l)
            con, sin, pc, ps = precios(p, pmin)
        elif l and not (a and peso > 0):   # Liverpool sin Amazon que cuente → Liverpool × % de venta de su gama
            p = F(l)
            con, sin = por_gama(l)
            pc, ps = F(con * 100) / p, F(sin * 100) / p
            aplicados[gama(l)] += 1
        else:
            p = ref
            con, sin, pc, ps = precios(p, pmin)
        antes = (f[k['sin caja']], f[k['con caja']])
        f[k['sin caja']], f[k['con caja']] = str(sin), str(con)
        f[k['ml']] = str(ml)
        f[k['precio promedio']] = str(round(float(p)))
        f[k['precio liverpool']], f[k['precio amazon']] = (str(x or '') for x in (l, a))
        # 0 = Amazon descartado por costar menos de la mitad · con SOLO_LIVERPOOL vacío: Amazon no pesa nada
        f[k['peso amazon']] = pct_txt(peso) if a and not SOLO_LIVERPOOL else ''
        f[k['porcentaje con caja']], f[k['porcentaje sin caja']] = pct_txt(pc), pct_txt(ps)
        if antes != (f[k['sin caja']], f[k['con caja']]):
            cambiados += 1
            detalle.append(f"{i} {f[k['marca']]} {f[k['nombre']]} ({f[k['visible']]}) · con caja {antes[1]}→{con} · sin caja {antes[0]}→{sin} · liv {l or '-'} amz {a or '-'} peso amz {pct_txt(peso)}" + (f" · gama {gama(l)} × {pct_txt(factor_con[gama(l)] * 100)} / {pct_txt(factor_sin[gama(l)] * 100)} %" if l and not (a and peso > 0) and not SOLO_LIVERPOOL else ''))

    print(f'regla base: con caja {pct_txt(CAJA_ALTO)} %→{pct_txt(CAJA_BAJO)} %, sin caja {pct_txt(SUELTO_ALTO)} %→{pct_txt(SUELTO_BAJO)} % (de {PISO} a {DESDE_MAX}) · mínimo {MIN_CAJA}/{MIN_SUELTO} · máximo {MAX_CAJA}/{MAX_SUELTO}')
    print(f'sin Liverpool, con precio de otra tienda (lista del dueño): {len(usadas_otras)}')
    print(f'sin tienda, estimados por su marca: {len(estimados)} (mediana general {round(float(mediana))}, mezcla {MEZCLA})')
    pesos = [v[5] for v in tienda.values() if v[2] and v[4]]
    print(f'Amazon y Liverpool juntos: {len(pesos)} · Amazon 35 %: {sum(x == AMZ_MAX for x in pesos)} · entre 25 y 35 %: {sum(0 < x < AMZ_MAX for x in pesos)} · descartado (<50 %): {sum(x == 0 for x in pesos)}')
    for _, n in GAMAS:
        print(f'  gama {n:>13}: {len(base_con.get(n, []))} con las dos tiendas (mínimo {MIN_GAMA}; general {pct_txt(general_con * 100)} / {pct_txt(general_sin * 100)} %) · se vende a {pct_txt(factor_con[n] * 100)} % (con caja) y {pct_txt(factor_sin[n] * 100)} % (sin caja) de Liverpool · exacto en Liverpool {round(float(ancla[n]))} · aplicado a {aplicados[n]}')
    print(f'con precio de tienda: {len(tienda)} · precios que cambian: {cambiados} · sin precio de tienda: {len(sin_precio)}')
    for ej in [500, 1000, 2000, 3000, 4000, 5000, 6000, 7500, 9000]:
        con, sin, pc, ps = precios(ej, pmin)
        print(f'  tienda {int(ej):>6} → con caja {con:>5} ({pct_txt(pc)} %) · sin caja {sin:>5} ({pct_txt(ps)} %)')
    print(f'perdieron la referencia (quedan en ámbar, precio sin tocar): {len(perdidos)}')
    if probar:
        for x in perdidos: print('  SIN REF', x)
        for x in detalle: print('  CAMBIA', x)
        for x in usadas_otras: print('  OTRA', x)
        for x in estimados: print('  ESTIMA', x)
        return
    # 30-nov, orden del dueño: «NO DEBE DE MODIFICARSE LO EXHIBIDO». Un recálculo solo cambia los archivados y los del
    # buscador; los exhibidos (visible = si en el archivo de ANTES) vuelven a su fila exacta. Su precio lo cambia el dueño
    # desde el celular. Para que el recálculo también toque los exhibidos: PROTEGER_EXHIBIDOS = False.
    if PROTEGER_EXHIBIDOS:
        viejo = {f[k['id']]: f for f in csv.reader(io.StringIO(ruta.read_bytes().decode('utf-8').lstrip('﻿')))}
        protegidos = 0
        for j in range(1, len(filas)):
            v = viejo.get(filas[j][k['id']])
            if v is not None and v[k['visible']].strip() == 'si':
                protegidos += filas[j] != v
                filas[j] = v
        print(f'exhibidos protegidos: {protegidos} filas que el recálculo habría cambiado se dejan como estaban')
    out = io.StringIO()
    csv.writer(out, lineterminator=fin).writerows([cab] + filas[1:])
    ruta.write_bytes((('﻿' if bom else '') + out.getvalue()).encode('utf-8'))
    (AQUI / 'sin_precio_tienda.txt').write_text('\n'.join(sin_precio) + '\n', encoding='utf-8')
    print('escrito', ruta, '· lista de los que faltan: datos/sin_precio_tienda.txt')


if __name__ == '__main__':
    main()
