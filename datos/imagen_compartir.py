# -*- coding: utf-8 -*-
"""Arma las dos imágenes que salen al compartir el enlace (WhatsApp, Instagram): la de siempre y la de la promoción.

5-dic, pedido del dueño: «actualiza la vista previa al compartir el link por whatsapp, los colores, el logo».
Antes (26/30-nov) se hicieron a mano: el nombre «Le Parfum» en morado (el color viejo de la tienda, #4A2340), la raya
en ámbar (#B97A2B) y la banda decía «si no lo tenemos, lo conseguimos» (desde el 5-dic ya no se pide lo que no hay).
Ahora salen de aquí, con los colores del logo que usa la página desde el 1-dic: azul marino #0B1140 y dorado #CFA14C.

Fuente fija: datos/fuente_compartir.jpg (copia de la imagen de siempre del 30-nov: sello, nombre y frascos sobre
blanco). De ahí se toma la franja de arriba; el nombre se repinta de morado a azul marino conservando su borde suave
(cada píxel guarda cuánta tinta tenía, solo cambia el color de la tinta). La banda de abajo se dibuja entera.

Uso:  python -I datos/imagen_compartir.py      → img/compartir_fragancias_2.jpg y img/compartir_diciembre_2.jpg
Los nombres llevan «_2» para que WhatsApp, que guarda la vista previa por dirección, no siga mostrando la vieja.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
FUENTE = RAIZ / "datos" / "fuente_compartir.jpg"
SALIDA = {"fragancias": RAIZ / "img" / "compartir_fragancias_2.jpg",
          "diciembre": RAIZ / "img" / "compartir_diciembre_2.jpg"}

AZUL = (11, 17, 64)        # --azul-marca #0B1140
ORO = (207, 161, 76)       # --oro #CFA14C
ORO_CLARO = (224, 185, 100)  # --oro-claro #E0B964
BLANCO = (255, 255, 255)
GRIS_AZUL = (88, 94, 128)  # el subtítulo de arriba a la derecha, azul marino aclarado

ANCHO, ALTO = 1200, 630
CORTE = 436                # aquí termina la franja blanca de arriba (sello, nombre, frascos)
RAYA = 8                   # alto de la raya dorada

FUENTES = Path("C:/Windows/Fonts")


def fuente(nombre, tam):
    return ImageFont.truetype(str(FUENTES / nombre), tam)


def repintar(im, caja, color, tope):
    """Tinta oscura sobre blanco → misma cantidad de tinta, otro color (conserva el borde suave)."""
    x0, y0, x1, y1 = caja
    px = im.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b = px[x, y]
            tinta = 1 - (r + g + b) / (3 * 255)
            if tinta < 0.02:
                continue
            a = min(1.0, tinta / tope)   # tope = la tinta del píxel más oscuro de ese texto (medida)
            px[x, y] = tuple(round(255 * (1 - a) + c * a) for c in color)


def franja_de_arriba():
    im = Image.open(FUENTE).convert("RGB").crop((0, 0, ANCHO, CORTE))
    repintar(im, (165, 25, 610, 150), AZUL, 0.85)        # «Le Parfum» (más oscuro: 46,28,42)
    repintar(im, (930, 60, 1150, 125), GRIS_AZUL, 0.67)  # «Perfumes originales en México» (86,84,85)
    return im


def lienzo():
    im = Image.new("RGB", (ANCHO, ALTO), AZUL)
    im.paste(franja_de_arriba(), (0, 0))
    ImageDraw.Draw(im).rectangle((0, CORTE, ANCHO, CORTE + RAYA - 1), fill=ORO)
    return im


def fragancias():
    im = lienzo()
    d = ImageDraw.Draw(im)
    d.text((60, 470), "Árabes, de diseñador y de nicho", font=fuente("georgia.ttf", 54), fill=BLANCO)
    d.text((62, 562), "Pide por WhatsApp y paga al recibir", font=fuente("segoeui.ttf", 30), fill=ORO_CLARO)
    return im


def diciembre():
    im = lienzo()
    d = ImageDraw.Draw(im)
    d.text((60, 466), "PROMOCIÓN DE DICIEMBRE  ·  DEL 1 AL 31", font=fuente("segoeui.ttf", 24), fill=ORO_CLARO)
    grande, chica = fuente("BOD_R.TTF", 72), fuente("segoeui.ttf", 25)
    for i, (pct, texto) in enumerate([("10 %", "al llevar 2 perfumes"), ("15 %", "al llevar 3 perfumes"),
                                      ("20 %", "al llevar 4 o más")]):
        x = 60 + i * 370
        if i:
            d.line((x - 30, 516, x - 30, 606), fill=ORO, width=1)
        d.text((x, 506), pct, font=grande, fill=BLANCO)
        d.text((x + 2, 590), texto, font=chica, fill=BLANCO)
    return im


def main():
    for clave, hacer in (("fragancias", fragancias), ("diciembre", diciembre)):
        hacer().save(SALIDA[clave], quality=90, optimize=True, progressive=True)
        print("ok", SALIDA[clave].relative_to(RAIZ))


if __name__ == "__main__":
    main()
