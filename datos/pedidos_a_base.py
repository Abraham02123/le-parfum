# Pedido → lista de la tienda (1-dic, orden del dueño: «cada que haga un pedido a un perfume que no tengamos en la base
# de datos, este perfume se guarda en automático en la base de datos»).
#
# Qué hace, cada 5 minutos (lo llama reconstruir.sh, después de fotos_pedidos.py):
#   1. Lee pedidos.json del repositorio PRIVADO de pedidos y junta los perfumes que todavía no se revisaron
#      (sin la marca `en_lista`).
#   2. Cada perfume CON id (elegido de la lista de 24.063 o traído de internet) que no esté en precios.csv se agrega a
#      precios.csv ARCHIVADO (visible = no, «no disponible»): queda guardado con su precio sugerido pero NO se muestra
#      en la tienda hasta que el dueño lo restaure (un toque en Perfumes y precios → Archivados). Por qué archivado:
#      el pedido dice que el perfume existe y lo quieren, no que el dueño quiera exhibirlo.
#      Si vino de internet (no está en los 24.063), su ficha (foto, notas, año) va también a datos/extra_internet.json,
#      igual que cuando se agrega desde Perfumes y precios; se toma del resultado guardado en busquedas.json.
#   3. Cada perfume ESCRITO A MANO se busca en internet UNA vez (la misma búsqueda del botón 🌐). Solo si sale una sola
#      ficha cuyo nombre coincide entero con lo escrito, se guarda en la lista como en el punto 2. Si no, queda como
#      está (no se adivina: un perfume equivocado en la lista es peor que uno que falta).
#   4. Marca cada perfume revisado (`en_lista`: true/false, y `base_id` si se reconoció uno escrito a mano) para no
#      revisarlo cada 5 minutos para siempre, y para que si el dueño lo QUITA de su lista no vuelva a aparecer solo.
# Orden de escritura: ficha → precios.csv → pedidos.json. Así la computadora nunca ve en la lista un perfume sin su
# ficha, y si algo falla a la mitad, la siguiente vuelta lo termina (cada paso mira lo que ya está).
# precios.csv se lee «en crudo» y su huella (sha) se calcula aquí: la forma normal de leer de GitHub devuelve el archivo
# VACÍO cuando pasa de 1 MB (hoy pesa 0,77 MB y crece con esto).
#
# Uso a mano: python -I datos/pedidos_a_base.py [--prueba]   (--prueba: dice qué haría, sin escribir nada)
import base64, csv, hashlib, io, json, subprocess, sys, tempfile, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

PEDIDOS, RAMA_P = 'Abraham02123/le-parfum-pedidos', 'main'
TIENDA, RAMA_T = 'Abraham02123/le-parfum', 'master'
FIRMA = {'name': 'Le Parfum', 'email': 'tienda@localhost'}
A_MANO_POR_VUELTA = 2      # búsquedas en internet por vuelta (cada una ~6-9 s; Amazon corta si se le pide mucho seguido)
EPOCA = {'P': 'Primavera', 'V': 'Verano', 'O': 'Otoño', 'I': 'Invierno'}
TODAS = ['Primavera', 'Verano', 'Otoño', 'Invierno']
# Lo que se guarda de una ficha: el formato de extra.json. Lo ya traducido para mostrar no va (el catálogo lo rehace).
CAMPOS_FICHA = ('fid', 'marca', 'nombre', 'genero', 'anio', 'acordes', 'salida', 'corazon', 'fondo', 'nota', 'votos',
                'fuente', 'arabe', 'marca_slug', 'nombre_slug')


def gh(*args, entrada=None):
    r = subprocess.run(['gh', 'api', *args], capture_output=True, encoding='utf-8', errors='replace', input=entrada)
    return r.returncode, r.stdout, r.stderr


def leer_json(repo, ruta, rama):
    cod, out, err = gh(f'repos/{repo}/contents/{ruta}?ref={rama}')
    if cod:
        if '404' in err or 'Not Found' in err: return None, None
        raise RuntimeError(f'no se pudo leer {ruta}: {err.strip()[:120]}')
    j = json.loads(out)
    return json.loads(base64.b64decode(j['content']).decode('utf-8')), j['sha']


def leer_crudo(repo, ruta, rama):
    """El archivo tal cual (sirve pasado 1 MB) y su sha de git, calculado igual que lo calcula git."""
    r = subprocess.run(['gh', 'api', '-H', 'Accept: application/vnd.github.raw+json', f'repos/{repo}/contents/{ruta}?ref={rama}'],
                       capture_output=True)
    if r.returncode: raise RuntimeError(f'no se pudo leer {ruta}: {r.stderr.decode("utf-8", "replace").strip()[:120]}')
    datos = r.stdout
    return datos, hashlib.sha1(b'blob %d\0' % len(datos) + datos).hexdigest()


def escribir(repo, ruta, rama, contenido_bytes, sha, mensaje):
    cuerpo = {'message': mensaje, 'branch': rama, 'content': base64.b64encode(contenido_bytes).decode(),
              'committer': FIRMA, 'author': FIRMA}
    if sha: cuerpo['sha'] = sha
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(cuerpo, f); tmp = f.name
    cod, _, err = gh('-X', 'PUT', f'repos/{repo}/contents/{ruta}', '--input', tmp)
    Path(tmp).unlink(missing_ok=True)
    if cod: raise RuntimeError(f'no se guardó {ruta}: {err.strip()[:120]}')


def buscador():
    """id → [id, marca, nombre, género, año, sin, con, épocas] de los 24.063 + extra (lo arma armar_catalogo.py, con
    el precio de la regla ya aplicado)."""
    return {str(x[0]): x for x in json.loads((AQUI.parent / 'buscador_perfumes.json').read_text(encoding='utf-8'))}


def fichas_de_busquedas():
    """fid → (ficha, sugerido) de los resultados de «Buscar en internet» guardados (los que el dueño pudo elegir)."""
    d, _ = leer_json(PEDIDOS, 'busquedas.json', RAMA_P)
    d = d if isinstance(d, dict) else {'busquedas': d or []}
    sale = {}
    for b in d.get('busquedas', []):
        r = b.get('resultado') or {}
        for f in r.get('fichas', []):
            sale[str(f.get('fid'))] = (f, f.get('sugerido') or r.get('sugerido'))
    return sale


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    prueba = '--prueba' in sys.argv
    pedidos, sha_p = leer_json(PEDIDOS, 'pedidos.json', RAMA_P)
    if not pedidos: return
    revisar = [it for p in pedidos.get('pedidos', []) for it in p.get('items', []) if 'en_lista' not in it]
    if not revisar: return                                    # lo normal: nada nuevo, una consulta a GitHub (~1 s)

    crudo, sha_csv = leer_crudo(TIENDA, 'precios.csv', RAMA_T)
    texto = crudo.decode('utf-8-sig')
    filas = list(csv.reader(io.StringIO(texto)))
    if len(filas) < 100 or 'id' not in filas[0]:              # nunca escribir sobre un archivo mal leído
        raise RuntimeError(f'precios.csv leído raro ({len(filas)} filas): no se toca')
    cab = filas[0]
    en_lista = {f[cab.index('id')].strip() for f in filas[1:] if f}
    base = buscador()
    inet = None                                               # se lee solo si hace falta
    nuevas_filas, nuevas_fichas, informe = [], [], []

    def guardar_en_lista(fid, it, ficha=None, sug=None):
        """Agrega el perfume a la lista (si no estaba). Devuelve True si queda en la lista."""
        nonlocal inet
        if fid in en_lista: return True
        if fid in base:
            x = base[fid]
            fila = {'marca': x[1], 'nombre': x[2], 'sin': x[5], 'con': x[6],
                    'temp': [EPOCA[e] for e in x[7] if e in EPOCA] or TODAS}
        else:
            if ficha is None:
                if inet is None: inet = fichas_de_busquedas()
                ficha, sug = inet.get(fid, (None, None))
            if not ficha or not sug:
                informe.append(f'«{it.get("nombre")}» (id {fid}): no encontré su ficha ni su precio; se reintenta en 5 minutos')
                return None
            nuevas_fichas.append({k: ficha[k] for k in CAMPOS_FICHA if k in ficha})
            fila = {'marca': ficha['marca'], 'nombre': ficha['nombre'], 'sin': sug['sin'], 'con': sug['con'],
                    'temp': list(ficha.get('temporadas') or []) or TODAS}
        f = [''] * len(cab)
        for col, v in (('id', fid), ('marca', fila['marca']), ('nombre', fila['nombre']), ('sin caja', str(int(fila['sin']))),
                       ('con caja', str(int(fila['con']))), ('disponible', 'no disponible'),
                       ('temporadas', ' / '.join(fila['temp'])), ('visible', 'no'), ('ml', '100')):
            if col in cab: f[cab.index(col)] = v
        nuevas_filas.append(f); en_lista.add(fid)
        informe.append(f'«{fila["marca"]} {fila["nombre"]}» → a la lista, archivado, {int(fila["con"])} con caja / {int(fila["sin"])} sin caja')
        return True

    a_mano, mi_base = 0, None
    for it in revisar:
        fid = str(it.get('id') or '').strip()
        if fid:
            r = guardar_en_lista(fid, it)
            if r is not None: it['en_lista'] = r
            continue
        if a_mano >= A_MANO_POR_VUELTA: continue              # los demás, en la siguiente vuelta
        a_mano += 1
        import buscar_internet as B
        if mi_base is None: mi_base = B.base_local()
        fids, arabes, propios = mi_base
        nombre = (it.get('marca', '') + ' ' + it.get('nombre', '')).strip()
        try:
            r = B.buscar(nombre, fids, arabes, propios)
        except Exception as e:
            informe.append(f'«{nombre}»: la búsqueda en internet falló ({str(e)[:60]}); se reintenta en 5 minutos'); continue
        # Solo una ficha que coincide ENTERA con lo escrito y no salió de un producto de tienda: no se adivina.
        exactas = {str(f['fid']): f for f in r['fichas'] if f.get('exacto') and not f.get('de_oferta')}
        if len(exactas) != 1:
            it['en_lista'] = False
            # 2-dic: no se adivina, pero se le ofrecen al dueño las opciones (primero las que coinciden enteras) para que
            # elija con un toque en Pedidos; al elegir, el perfume queda con su número y entra solo a la lista en la
            # siguiente vuelta. Sin esto, un perfume escrito a mano y dudoso nunca llegaba a la lista.
            orden = sorted(r['fichas'], key=lambda f: (not f.get('exacto'), bool(f.get('de_oferta'))))
            vistos, cands = set(), []
            for f in orden:
                if f.get('fid') and str(f['fid']) not in vistos and len(cands) < 4:
                    vistos.add(str(f['fid'])); cands.append({'id': str(f['fid']), 'marca': f.get('marca', ''), 'nombre': f.get('nombre', '')})
            if cands: it['candidatos'] = cands
            informe.append(f'«{nombre}» escrito a mano: {len(exactas)} fichas coinciden enteras; no se adivina: {len(cands)} opciones para que elijas en Pedidos')
            continue
        fid, f = next(iter(exactas.items()))
        ok = guardar_en_lista(fid, it, None if f.get('ya_en_base') else f, None if f.get('ya_en_base') else (f.get('sugerido') or r.get('sugerido')))
        if ok is None: continue
        it['en_lista'], it['base_id'], it['base_nombre'] = ok, fid, f'{f.get("marca")} {f.get("nombre")}'

    for linea in informe: print('pedidos → lista:', linea)
    if prueba: return

    if nuevas_fichas:
        actuales, sha_x = leer_json(TIENDA, 'datos/extra_internet.json', RAMA_T)
        actuales = actuales or []
        hay = {str(x.get('fid')) for x in actuales}
        faltan = [x for x in nuevas_fichas if str(x['fid']) not in hay]
        if faltan:
            escribir(TIENDA, 'datos/extra_internet.json', RAMA_T,
                     (json.dumps(actuales + faltan, ensure_ascii=False, indent=1) + '\n').encode('utf-8'), sha_x,
                     'Fichas de internet (de un pedido): ' + ', '.join(x['nombre'] for x in faltan)[:80])
    if nuevas_filas:
        fin = '\r\n' if '\r\n' in texto[:5000] else '\n'
        out = io.StringIO(); w = csv.writer(out, lineterminator=fin)
        for f in nuevas_filas: w.writerow(f)
        nuevo = crudo if crudo.endswith(b'\n') else crudo + fin.encode()
        nuevo += out.getvalue().encode('utf-8')
        escribir(TIENDA, 'precios.csv', RAMA_T, nuevo, sha_csv,
                 f'Pedidos → lista: {len(nuevas_filas)} perfume(s) nuevo(s), archivados')
    # Las marcas en pedidos.json: se relee y se aplican sobre lo más nuevo (el teléfono pudo guardar mientras tanto).
    marcas = {it['k']: {c: it[c] for c in ('en_lista', 'base_id', 'base_nombre') if c in it}
              for it in revisar if it.get('k') and 'en_lista' in it}
    if not marcas: return
    for intento in range(3):
        d, sha = leer_json(PEDIDOS, 'pedidos.json', RAMA_P)
        for p in d.get('pedidos', []):
            for it in p.get('items', []):
                if it.get('k') in marcas and 'en_lista' not in it: it.update(marcas[it['k']])
        try:
            escribir(PEDIDOS, 'pedidos.json', RAMA_P, (json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode('utf-8'),
                     sha, f'Pedidos → lista: {len(marcas)} perfume(s) revisado(s)')
            return
        except RuntimeError as e:
            err = e; time.sleep(2)
    print(f'pedidos → lista: no se guardaron las marcas (se repite en 5 minutos; no duplica nada): {err}')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f'pedidos → lista: 🔴 {e}')
