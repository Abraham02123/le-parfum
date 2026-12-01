# Foto para los perfumes de un pedido que se escribieron a mano (1-dic, pedido del dueño: perfumes que «pudieran no
# estar en la base de datos… con el puro nombre dejar el pedido y que tengan la imagen y todo como siempre»).
#
# Qué hace: lee pedidos.json del repositorio PRIVADO de pedidos (con `gh`, la sesión de GitHub de esta computadora),
# y a cada perfume escrito a mano que todavía no tiene foto le busca una en Amazon México: entre los resultados de la
# búsqueda «<nombre> perfume» elige el que comparte más palabras del nombre (al menos la mitad). Lo marca
# `foto_buscada` aunque no encuentre nada, para no buscarlo cada 5 minutos para siempre.
# Los perfumes de la lista (con id) no se tocan: esos ya tienen su foto.
# Si alguien guardó desde el teléfono justo a la vez, GitHub rechaza esta escritura y se reintenta en la siguiente vuelta.
#
# Lo llama reconstruir.sh cada 5 minutos. Sin nada pendiente cuesta una consulta a GitHub (~1 s) y no escribe nada.
# Uso a mano: python -I datos/fotos_pedidos.py [--prueba]   (--prueba: busca e imprime, sin guardar)
import base64, html, json, re, subprocess, sys, tempfile, unicodedata, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import precio_tienda as L   # noqa: E402  (L.pedir: la misma petición simple que ya usa precio_amazon.py)

REPO = 'Abraham02123/le-parfum-pedidos'
RAMA = 'main'
VACIAS = {'de', 'la', 'le', 'el', 'the', 'eau', 'parfum', 'perfume', 'toilette', 'edp', 'edt', 'ml', 'for', 'men', 'women',
          'pour', 'homme', 'femme', 'y', 'and', 'con', 'sin', 'caja'}


def gh(*args, entrada=None):
    r = subprocess.run(['gh', 'api', *args], capture_output=True, text=True, encoding='utf-8', input=entrada)
    return r.returncode, r.stdout, r.stderr


def palabras(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))
    s = re.sub(r'[^a-z0-9 ]', ' ', s)
    return [w for w in s.split() if len(w) >= 2 and w not in VACIAS]


def buscar_foto(nombre):
    t = L.pedir('https://www.amazon.com.mx/s?k=' + urllib.parse.quote_plus(nombre + ' perfume'), intentos=1)
    if 'captcha' in t.lower():
        raise RuntimeError('Amazon pide comprobar que no es un robot')
    buscadas = set(palabras(nombre))
    if not buscadas: return None
    mejor, puntos = None, 0
    for tag in re.findall(r'<img[^>]*class="s-image"[^>]*>', t):
        src = re.search(r'\ssrc="([^"]+)"', tag); alt = re.search(r'\salt="([^"]*)"', tag)
        if not src or not alt: continue
        p = len(buscadas & set(palabras(html.unescape(alt.group(1)))))
        if p > puntos: mejor, puntos = src.group(1), p
    return mejor if mejor and puntos * 2 >= len(buscadas) else None


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # la consola de Windows no sabe escribir «→»
    prueba = '--prueba' in sys.argv
    cod, out, err = gh(f'repos/{REPO}/contents/pedidos.json?ref={RAMA}')
    if cod: print(f'fotos de pedidos: no se pudo leer pedidos.json ({err.strip()[:120]})'); return
    j = json.loads(out)
    datos = json.loads(base64.b64decode(j['content']).decode('utf-8'))
    pendientes = [it for p in datos.get('pedidos', []) for it in p.get('items', [])
                  if not it.get('id') and not it.get('foto') and not it.get('foto_buscada')]
    if not pendientes: return
    puestas = 0
    for it in pendientes[:10]:   # pocas por vuelta: Amazon corta si se le pide mucho seguido
        try:
            url = buscar_foto(it.get('nombre', ''))
        except Exception as e:
            print(f'fotos de pedidos: {it.get("nombre")}: {e}'); break
        if url: it['foto'], it['foto_de'] = url, 'amazon'; puestas += 1
        it['foto_buscada'] = True
        print(f'fotos de pedidos: «{it.get("nombre")}» → {url or "sin foto que coincida"}')
    if prueba: return
    cuerpo = {'message': f'Fotos de pedidos: {puestas} de {len(pendientes[:10])}', 'branch': RAMA, 'sha': j['sha'],
              'content': base64.b64encode((json.dumps(datos, ensure_ascii=False, indent=1) + '\n').encode('utf-8')).decode(),
              'committer': {'name': 'Le Parfum', 'email': 'tienda@localhost'}}
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(cuerpo, f); ruta = f.name
    cod, _, err = gh('-X', 'PUT', f'repos/{REPO}/contents/pedidos.json', '--input', ruta)
    Path(ruta).unlink(missing_ok=True)
    if cod: print(f'fotos de pedidos: no se guardó (se reintenta en 5 minutos): {err.strip()[:120]}')


if __name__ == '__main__':
    main()
