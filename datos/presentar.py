# Cómo se PRESENTA un perfume en la tienda: notas en español, familia, épocas del año, concentración y descripción.
# Sacado de armar_catalogo.py el 1-dic (antes vivía ahí y solo lo usaba el catálogo) para que «Buscar en internet»
# (buscar_internet.py) muestre un perfume nuevo EXACTAMENTE como lo mostrará el catálogo, con la misma cuenta.
# armar_catalogo.py lo importa: catalogo.js salió idéntico byte a byte antes y después del cambio.
import json, pathlib, re

AQUI = pathlib.Path(__file__).parent
leer = lambda n: json.loads((AQUI / n).read_text(encoding='utf-8'))
es = leer('notas_es.json')
# Notas de los perfumes fuera de los 500 originales (27-nov): solo rellenan lo que notas_es.json no tiene.
if (AQUI / 'notas_es_extra.json').exists():
    es = {**leer('notas_es_extra.json'), **es}
# Correcciones del revisor (26-nov): términos de Latinoamérica y nombres de ingrediente sin traducir.
es.update({'grapefruit': 'toronja', 'blood grapefruit': 'toronja sanguina', 'pink grapefruit': 'toronja rosa',
           'grapefruit blossom': 'flor de toronja', 'whipped cream': 'crema batida', 'herbal': 'herbáceo',
           'herbal notes': 'notas herbáceas', 'civetta': 'civeta', 'passionfruit': 'maracuyá', 'cupcake': 'cupcake'})
es = {k.replace('™', ''): v.replace('™', '') for k, v in es.items()}
tr = lambda n: es.get(n.replace('™', ''), n.replace('™', ''))

FAMILIA = {}
for fam, acordes in {
    'Amaderada': 'woody earthy patchouli mossy',
    'Dulce': 'sweet vanilla caramel honey almond nutty lactonic coconut coffee chocolate cacao',
    'Cítrica': 'citrus',
    'Fresca': 'fresh aquatic marine ozonic green',
    'Aromática': 'aromatic lavender herbal|fresh spicy',
    'Floral': 'floral rose tuberose iris violet powdery aldehydic musky|white floral|yellow floral',
    'Frutal': 'fruity cherry tropical',
    'Oriental': 'amber balsamic cinnamon tobacco|warm spicy|soft spicy',
    'Cuero y oud': 'leather animalic oud smoky',
}.items():
    for a in re.split(r'[ |]', acordes.replace('fresh spicy', 'fresh_spicy').replace('white floral', 'white_floral')
                       .replace('yellow floral', 'yellow_floral').replace('warm spicy', 'warm_spicy').replace('soft spicy', 'soft_spicy')):
        if a:
            FAMILIA[a.replace('_', ' ')] = fam
ADJ = {'Amaderada': 'amaderado', 'Dulce': 'dulce', 'Cítrica': 'cítrico', 'Fresca': 'fresco', 'Aromática': 'aromático',
       'Floral': 'floral', 'Frutal': 'frutal', 'Oriental': 'oriental', 'Cuero y oud': 'de cuero y oud'}
PARA = {'mujer': 'para mujer', 'hombre': 'para hombre', 'unisex': 'para mujer y hombre'}


def concentracion_de(nombre):
    n = nombre.lower()
    for pat, c in ((r'extrait', 'Extrait'), (r'eau de parfum|\bedp\b', 'EDP'), (r'eau de toilette|\bedt\b', 'EDT'),
                   (r'eau de cologne|\bcologne\b', 'Colonia'), (r'\bparfum\b|\bperfume\b|\belixir\b', 'Parfum')):
        if re.search(pat, n): return c
    return None

def lista_es(ns, k=None):
    vistos, out = set(), []
    for n in ns:
        t = tr(n)
        if t not in vistos:
            vistos.add(t); out.append(t)
    return out[:k] if k else out

def y(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' y ' + xs[-1]

def descripcion(p, x):
    partes = [f"{p['nombre']} de {p['marca']} es un perfume {ADJ.get(p['familia'], 'de autor')} {PARA[p['genero']]}"
              + (f", lanzado en {p['anio']}." if p['anio'] else '.')]
    s, c, f = (lista_es(x[k], 2) for k in ('salida', 'corazon', 'fondo'))
    if s and c and f:
        partes.append(f"Abre con {y(s)}, en el corazón tiene {y(c)} y deja un fondo de {y(f)}.")
    elif s:
        partes.append(f"Sus notas principales son {y(lista_es(x['salida'] + x['corazon'] + x['fondo'], 4))}.")
    if x['acordes']:
        partes.append(f"Lo que más se siente: {y([tr(a) for a in x['acordes'][:3]])}.")
    return ' '.join(partes)

cap = lambda s: s[:1].upper() + s[1:]

# ── Épocas del año (27-nov, pedido del dueño: «primavera, verano, otoño o invierno; puede ser más de una») ─────
# Se ESTIMAN de los 5 acordes principales (lo que más se siente): cada acorde tiene una «temperatura»: + fresco y
# ligero (va con calor), − cálido y denso (va con frío). Se promedian dando más peso al primero.
#   promedio ≥ +0,35 → Primavera y Verano · ≤ −0,35 → Otoño e Invierno · en medio → Primavera y Otoño (entretiempo).
#   Un floral entre los 3 primeros suma Primavera salvo que el perfume sea muy cálido.
# Revisado a mano en conocidos: Light Blue y Cool Water → primavera y verano; Black Opium y Tobacco Vanille → otoño
# e invierno; Bleu de Chanel y Eros → primavera y otoño. Es una estimación: el dueño la cambia perfume por perfume
# en precios.html (columna «temporadas» de precios.csv) y esa manda sobre esta.
TEMP = {
    'citrus': 2, 'fresh': 2, 'aquatic': 2, 'marine': 2, 'ozonic': 2, 'salty': 1.5, 'tropical': 1.5, 'green': 1.5,
    'fresh spicy': 1, 'aromatic': 1, 'fruity': 1, 'coconut': 1, 'herbal': 1, 'lavender': 0.8,
    'white floral': 0.5, 'floral': 0.5, 'yellow floral': 0.5, 'anis': 0.5, 'vodka': 0.5, 'metallic': 0.5,
    'rose': 0.3, 'violet': 0.3, 'tuberose': 0, 'cannabis': 0, 'musky': 0, 'aldehydic': 0, 'iris': 0, 'powdery': -0.2,
    'woody': -0.5, 'sweet': -0.8, 'soft spicy': -0.8, 'mossy': -0.8, 'lactonic': -0.8, 'cherry': -0.8,
    'earthy': -1, 'patchouli': -1, 'almond': -1, 'nutty': -1, 'honey': -1.2,
    'vanilla': -1.5, 'warm spicy': -1.5, 'amber': -1.5, 'leather': -1.5, 'cinnamon': -1.5, 'caramel': -1.5,
    'balsamic': -1.5, 'animalic': -1.5, 'coffee': -1.5, 'cacao': -1.5, 'chocolate': -1.5, 'rum': -1.5, 'whiskey': -1.5,
    'tobacco': -2, 'oud': -2, 'smoky': -2,
}
PESO = [1.0, 0.8, 0.6, 0.45, 0.35]
FLORAL = {'floral', 'white floral', 'rose', 'yellow floral', 'violet', 'tuberose', 'iris'}
EPOCAS = ['Primavera', 'Verano', 'Otoño', 'Invierno']
sin_temperatura = set()


def temporadas(acordes):
    sin_temperatura.update(a for a in acordes[:5] if a not in TEMP)
    a = [x for x in acordes[:5] if x in TEMP]
    if not a: return EPOCAS[:]
    w = PESO[:len(a)]
    sc = sum(TEMP[x] * k for x, k in zip(a, w)) / sum(w)
    t = {'Primavera', 'Verano'} if sc >= 0.35 else {'Otoño', 'Invierno'} if sc <= -0.35 else {'Primavera', 'Otoño'}
    if set(acordes[:3]) & FLORAL and sc > -1.1: t.add('Primavera')
    return [e for e in EPOCAS if e in t]
