#!/usr/bin/env python3
"""Carrusel 1080x1350 con texto grande para @regalavale.es (mismo estilo que los Reels).

Uso: python3 carrusel_blog.py datos.json carpeta_salida prefijo
datos.json: igual que reel_blog.py ({"gancho", "ideas" (3-4), "etiqueta"}).
Genera prefijo-1.jpg (portada) … prefijo-N.jpg (cierre con llamada a crear el vale).
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel_blog as R

W, H = 1080, 1350


def fondo():
    capa = Image.new('RGB', (W // 4, H // 4), R.TINTA)
    d = ImageDraw.Draw(capa)
    for (x, y, r, c) in [(250, 30, 130, R.VIOLETA), (10, 300, 120, R.ROSA), (240, 330, 80, (43, 75, 255))]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v * .55 + R.TINTA[i] * .45) for i, v in enumerate(c)))
    return capa.filter(ImageFilter.GaussianBlur(50)).resize((W, H), Image.BICUBIC).convert('RGBA')


def marca(img):
    d = ImageDraw.Draw(img)
    f = R.UNB(34, 'Bold')
    d.text((80, 70), 'regalavale.es', font=f, fill=R.LIMA)


def guarda(img, ruta):
    img.convert('RGB').save(ruta, quality=90)


def main():
    datos = json.load(open(sys.argv[1], encoding='utf-8'))
    out, pre = sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    ideas = [i.strip() for i in datos['ideas'] if i.strip()][:4]
    ideas = [i[0].lower() + i[1:] if i[:2] != i[:2].upper() else i for i in ideas]
    import estilos
    nombre = estilos.elige(datos)
    if nombre != 'noche':
        datos['ideas'] = ideas
        st = estilos.crea(nombre, datos, carrusel=True)
        rutas = [os.path.join(out, f'{pre}-{k + 1}.jpg') for k in range(len(ideas) + 2)]
        for k, r in enumerate(rutas): guarda(st.escena(k, estilos.FIN), r)
        print(','.join(os.path.basename(r) for r in rutas))
        print('estilo:', nombre, file=sys.stderr)
        return

    BG = fondo()
    rutas = []

    # 1. Portada
    im = BG.copy(); marca(im)
    fg, lg, t = R.ajusta(datos['gancho'], 'Unbounded[wght].ttf', [116, 106, 96, 88, 80], W - 160, 5)
    g = R.texto_rgba(lg, fg, R.BLANCO, 1.18, ancho=W - 100)
    eti = R.pildora(datos.get('etiqueta', 'Ideas de regalo').upper(), R.MAN(40, 'ExtraBold'), R.LIMA, R.TINTA)
    y = H / 2 - 20
    R.pega(im, eti, W / 2, y - g.height / 2 - 70)
    R.pega(im, g, W / 2, y)
    R.pega(im, R.texto_rgba(['Desliza: ideas que caben en un vale →'], R.MAN(42, 'Bold'), R.SUAVE, 1.2), W / 2, y + g.height / 2 + 80)
    rutas.append(os.path.join(out, f'{pre}-1.jpg')); guarda(im, rutas[-1])

    # 2..N-1. Un vale por idea
    for k, idea in enumerate(ideas):
        im = BG.copy(); marca(im)
        v = R.vale(idea, k + 1, len(ideas))
        R.pega(im, v, W / 2, H / 2 + 40, 1.0, 3 if k % 2 == 0 else -3, .98)
        rutas.append(os.path.join(out, f'{pre}-{k + 2}.jpg')); guarda(im, rutas[-1])

    # N. Cierre
    im = BG.copy(); marca(im)
    R.pega(im, R.texto_rgba(['Escríbelo en', 'un vale'], R.UNB(104), R.BLANCO, 1.18), W / 2, 400)
    R.pega(im, R.texto_rgba(['gratis'], R.SER(190), R.LIMA, 1.0), W / 2, 640)
    R.pega(im, R.texto_rgba(['En 2 minutos, desde el móvil.', 'Imprímelo o mándalo por WhatsApp.'], R.MAN(50, 'Bold'), R.SUAVE, 1.35), W / 2, 850)
    R.pega(im, R.pildora('regalavale.es', R.UNB(70, 'Black'), R.LIMA, R.TINTA, padx=60, pady=34), W / 2, 1060)
    R.pega(im, R.texto_rgba(['Enlace en la bio'], R.MAN(44, 'ExtraBold'), R.BLANCO, 1.2), W / 2, 1190)
    rutas.append(os.path.join(out, f'{pre}-{len(ideas) + 2}.jpg')); guarda(im, rutas[-1])
    print(','.join(os.path.basename(r) for r in rutas))


if __name__ == '__main__':
    main()
