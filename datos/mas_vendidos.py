# Los más vendidos FUERA de la tienda (1-dic, pedido del dueño): «en destacados por los perfumes más populares (cuáles se
# venden más a nivel México o mundial, no de mi tienda) y más gustado o popular entre las personas en general, y ponlas en
# ese orden».
#
# QUÉ HACE: lee las listas públicas de «más vendidos» de perfume y, para cada perfume del catálogo que aparece en alguna,
# guarda el MEJOR puesto que tiene en cualquiera de ellas. armar_catalogo.py lo copia al catálogo («ventas») y la tienda
# ordena «Destacados» así: primero los que aparecen en esas listas (del mejor puesto al peor) y después el resto por lo
# gustados que son entre la gente (cuánta gente los calificó en Fragrantica, pesado por la nota que les dio).
#
# LISTAS (todas públicas y gratis):
#   México  · Amazon México, perfumes de mujer y de hombre y la general de perfumes (se actualiza cada hora con sus ventas)
#           · Sephora México, fragancias de mujer y de hombre ordenadas por «Más vendidos»
#   Mundo   · Amazon Estados Unidos, fragancias de mujer y de hombre y la general
# LIMITACIONES, dichas antes que el resultado:
#   · Amazon enseña de entrada solo los puestos 1-30 de cada página (1-30 y 51-80 con la página 2); los 31-50 y 81-100
#     se cargan al bajar la pantalla y aquí no llegan.
#   · Amazon casi no vende Dior, Chanel ni Tom Ford (las marcas no se lo permiten), por eso se suma Sephora México.
#     Aun así Chanel no se vende en Sephora México: Chanel puede quedar sin puesto aunque venda mucho.
#   · No hay ninguna lista pública de ventas de TODO México: estas son las de dos tiendas grandes.
#   · Un «set» de regalo cuenta como venta de su perfume (es el mismo perfume en caja de regalo).
#
# USO:  python datos/mas_vendidos.py            → usa las páginas guardadas en datos/mas_vendidos_paginas/
#       python datos/mas_vendidos.py --bajar    → las vuelve a bajar (Edge sin ventana; ~5 min) y después empareja
# SALIDA: datos/mas_vendidos.json (lo lee armar_catalogo.py) y datos/mas_vendidos_revisar.csv (qué título de qué lista
#         se emparejó con qué perfume, para revisarlo a ojo).
import csv, html, json, os, re, subprocess, sys, unicodedata, datetime
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PAG = RAIZ / 'datos' / 'mas_vendidos_paginas'
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PERFIL = RAIZ / 'datos' / 'precio_amazon_edge' / 'perfil_mas_vendidos'

AMZ_MX, AMZ_US = 'https://www.amazon.com.mx/gp/bestsellers/beauty/', 'https://www.amazon.com/gp/bestsellers/beauty/'
SEPH = 'https://www.sephora.com.mx/categories/fragancias/{}?srule=bestSellerDesc&start=0&sz=120'
PAGINA2 = '/ref=zg_bs_pg_2_beauty?ie=UTF8&pg=2'
PAGINAS = {   # archivo: (dirección, país)
    'mx_muj1': (AMZ_MX + '10178394011', 'México'), 'mx_muj2': (AMZ_MX + '10178394011' + PAGINA2, 'México'),
    'mx_hom1': (AMZ_MX + '10178387011', 'México'), 'mx_hom2': (AMZ_MX + '10178387011' + PAGINA2, 'México'),
    'mx_todo': (AMZ_MX + '10178384011', 'México'),
    'sephmx_muj': (SEPH.format('mujer'), 'México'), 'sephmx_hom': (SEPH.format('hombre'), 'México'),
    'us_muj1': (AMZ_US + '11056931', 'Estados Unidos'), 'us_muj2': (AMZ_US + '11056931' + PAGINA2, 'Estados Unidos'),
    'us_hom1': (AMZ_US + '11056761', 'Estados Unidos'), 'us_hom2': (AMZ_US + '11056761' + PAGINA2, 'Estados Unidos'),
    'us_todo': (AMZ_US + '11056591', 'Estados Unidos'),
}
NOMBRE_LISTA = {'mx': 'Amazon México', 'sephmx': 'Sephora México', 'us': 'Amazon Estados Unidos'}


def bajar(url):
    # Una a la vez: dos Edge con el mismo perfil se pisan y devuelven la página vacía.
    p = subprocess.Popen([EDGE, '--headless=new', '--disable-gpu', '--no-first-run', f'--user-data-dir={PERFIL}',
                          '--blink-settings=imagesEnabled=false', '--virtual-time-budget=9000', '--dump-dom', url],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        out, _ = p.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
        return ''
    return out.decode('utf-8', 'replace')


def titulos(nombre, t):
    """[(puesto, título)] de una página guardada."""
    if nombre.startswith('seph'):
        i = t.find('search-result-items')   # antes de la cuadrícula hay un carrusel de otros productos: se salta
        vistos = []
        for b, n in re.findall(r'data-brand="([^"]*)"[^>]*?data-product-name="([^"]*)"', t[i:] if i > 0 else ''):
            k = html.unescape(b) + ' ' + html.unescape(n)
            if k not in vistos: vistos.append(k)
        return list(enumerate(vistos, 1))
    return [(int(a), html.unescape(b).strip()) for a, b in
            re.findall(r'zg-bdg-text">#(\d+)<.*?_cDEzb_p13n-sc-css-line-clamp-\d+[^>]*>([^<]+)<', t, re.S)]


def norm(s):
    s = unicodedata.normalize('NFD', str(s).lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').replace('&', ' and ').replace("'", '').replace('’', '')
    return ' ' + re.sub(r'[^a-z0-9]+', ' ', s).strip() + ' '


# Cómo puede aparecer la marca en un título (el primero es el nombre en el catálogo ya normalizado).
ALIAS = {'yves saint laurent': ['yves saint laurent', 'ysl', 'saint laurent'], 'giorgio armani': ['giorgio armani', 'emporio armani', 'armani'],
         'dolce and gabbana': ['dolce and gabbana', 'dolce gabbana', 'd g'], 'paco rabanne': ['paco rabanne', 'rabanne'],
         'jean paul gaultier': ['jean paul gaultier', 'gaultier'], 'hugo boss': ['hugo boss', 'boss'], 'calvin klein': ['calvin klein', 'ck'],
         'mugler': ['thierry mugler', 'mugler'], 'davidoff': ['zino davidoff', 'davidoff'], 'ralph lauren': ['ralph lauren fragrances', 'ralph lauren']}
# Palabras que no distinguen un perfume de otro (tipo, tamaño, para quién).
GENERICAS = set('eau de du la le l the pour for men women homme femme man woman uomo donna parfum toilette cologne edp edt perfume '
                'spray agua colonia fragancia'.split())
# Palabras que marcan OTRA versión del perfume (si el título la trae y el nombre del catálogo no, es otro perfume).
VERSIONES = set('intense intenso elixir night nuit sport blue red energy black vip aqua sillage absolu absolute extreme prive privee '
                'noir gold rouge fraiche parfum flame paradise garden fresh royal oud tonka platinum silver crystal pure ultra '
                'legere essence collector supremacy limited cologne mist body hair bruma corporal minis mini infinite sweet glaze '
                'chemistry'.split())
HOMBRE = (' hombre ', ' hombres ', ' men ', ' man ', ' homme ', ' uomo ', ' caballero ', ' masculino ', ' him ')
MUJER = (' mujer ', ' mujeres ', ' women ', ' woman ', ' femme ', ' donna ', ' dama ', ' femenino ', ' her ')


def limpiar_titulo(tn):
    # «Eau de Parfum» / «agua de perfume» dice el tipo, no la versión: se quita antes de buscar versiones.
    for fr in (' eau de parfum ', ' eau de toilette ', ' eau de cologne ', ' agua de perfume ', ' agua de tocador '):
        tn = tn.replace(fr, ' ')
    return tn


def empareja(p, tn, estricto=False, tv=None):
    """¿El título tn (normalizado) es este perfume? Devuelve cuántas palabras del nombre coinciden (más = más preciso) o 0.
    tv = el título solo hasta la primera «|»: lo que Amazon pone después es descripción («Long Lasting Sweet Fragrance») y
    no debe contar como otra versión del perfume."""
    tv = tv or tn
    marca = norm(p['marca']).strip()
    alias = ALIAS.get(marca, [marca])
    # La marca tiene que estar al principio del título (en las primeras 6 palabras) o tras «by»: evita que «Lattafa Yara
    # Tous» cuente como un perfume de la marca Tous.
    cabeza = ' ' + ' '.join(tn.split()[:6]) + ' '
    a = next((a for a in alias if f' {a} ' in cabeza or f' by {a} ' in tn), None)
    if not a: return 0
    resto = limpiar_titulo(tn.replace(f' {a} ', ' ', 1))
    nm = norm(p['nombre'])
    for al in alias: nm = nm.replace(f' {al} ', ' ')   # «Azzaro pour Homme» → «pour homme»
    palabras = [w for w in nm.split() if w not in GENERICAS]
    if palabras:
        if not all(f' {w} ' in resto for w in palabras): return 0
    else:
        # El nombre es solo la marca + «pour homme»/«pour femme»: tiene que estar esa frase entera en el título.
        frase = nm.strip()
        if not frase or f' {frase} ' not in resto: return 0
    nombre_todo = set(norm(p['nombre']).split())
    resto_v = limpiar_titulo(tv.replace(f' {a} ', ' ', 1))
    if any(f' {v} ' in resto_v and v not in nombre_todo for v in VERSIONES): return 0
    # Al revés: si el nombre del catálogo trae la versión («Le Beau Le Parfum», «1 Million Parfum»), el título también.
    nm_limpio = limpiar_titulo(norm(p['nombre']))
    if any(f' {v} ' in nm_limpio and f' {v} ' not in resto for v in VERSIONES): return 0
    # Concentración: «Libre Eau de Toilette» no es el «Libre Eau de Parfum» de la lista.
    nn = norm(p['nombre'])
    if ' toilette ' in nn and ' parfum ' in tn and ' toilette ' not in tn: return 0
    if estricto:
        # Las listas de Sephora traen solo marca + [SET] + nombre + concentración: si sobra otra palabra, es otra versión
        # («BLACK OPIUM PINK GLAZE» no es Black Opium).
        sobra = [w for w in resto.split() if w not in nombre_todo and w not in GENERICAS and w not in ('set', 'edp', 'edt', 'eau')
                 and not any(w in al.split() for al in alias)]
        if sobra: return 0
    if p.get('genero') == 'hombre' and any(m in tn for m in MUJER) and not any(h in tn for h in HOMBRE): return 0
    if p.get('genero') == 'mujer' and any(h in tn for h in HOMBRE) and not any(m in tn for m in MUJER): return 0
    return len(palabras) + 1


def main():
    if '--bajar' in sys.argv:
        PAG.mkdir(parents=True, exist_ok=True)
        for nombre, (url, _) in PAGINAS.items():
            t = bajar(url)
            if len(t) > 50000: (PAG / f'{nombre}.html').write_text(t, encoding='utf-8')
            print(('ok ' if len(t) > 50000 else '⚠ vacía, se conserva la anterior ') + nombre, len(t))
    t = (RAIZ / 'catalogo.js').read_text(encoding='utf-8')
    i = t.index('window.CATALOGO =')
    cat = json.loads(t[i + 17:].strip().rstrip(';'))
    # El catálogo publicado no trae los archivados; se empareja contra precios.csv + la fuente para no perder a nadie
    # que vuelva. Para lo que ordena la tienda basta el catálogo: lo que no está en él no se ordena.
    puestos, filas, fechas = {}, [], {}
    for nombre in PAGINAS:
        f = PAG / f'{nombre}.html'
        if not f.exists(): print('⚠ falta', f.name); continue
        fechas[nombre] = datetime.datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
        lista = NOMBRE_LISTA[nombre.split('_')[0]]
        for pos, ti in titulos(nombre, f.read_text(encoding='utf-8')):
            tn = norm(ti)
            tv = norm(ti.split('|')[0])
            cands = [(empareja(p, tn, nombre.startswith('seph'), tv), p) for p in cat]
            cands = [c for c in cands if c[0] > 0]
            if not cands: continue
            mejor = max(c[0] for c in cands)
            for _, p in [c for c in cands if c[0] == mejor]:   # empate = el mismo nombre en dos fichas (p. ej. EDT y EDP)
                filas.append({'id': p['id'], 'perfume': f"{p['marca']} {p['nombre']}", 'lista': lista, 'pagina': nombre, 'puesto': pos, 'titulo': ti})
                ant = puestos.get(p['id'])
                if not ant or pos < ant['puesto']:
                    puestos[p['id']] = {'puesto': pos, 'lista': lista, 'titulo': ti[:120]}
    salida = {'generado': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'paginas': fechas, 'puestos': puestos}
    (RAIZ / 'datos' / 'mas_vendidos.json').write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding='utf-8')
    with open(RAIZ / 'datos' / 'mas_vendidos_revisar.csv', 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['id', 'perfume', 'lista', 'pagina', 'puesto', 'titulo'])
        w.writeheader(); w.writerows(sorted(filas, key=lambda r: (r['perfume'], r['puesto'])))
    print(f'{len(puestos)} de {len(cat)} perfumes del catálogo aparecen en alguna lista de más vendidos')
    for k, v in sorted(puestos.items(), key=lambda kv: kv[1]['puesto']):
        p = next(x for x in cat if x['id'] == k)
        print(f"  #{v['puesto']:>3} {v['lista']:<22} {p['marca']} · {p['nombre']}  ←  {v['titulo'][:70]}")


if __name__ == '__main__':
    main()
