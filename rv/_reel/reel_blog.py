#!/usr/bin/env python3
"""Reel vertical 1080x1920 (≈16 s) con texto grande para @regalavale.es.

Uso: python3 reel_blog.py datos.json salida.mp4 [portada.jpg]
datos.json: {"gancho": "...", "ideas": ["una ruta de montaña al mes", ...] (3-4),
             "etiqueta": "Ideas para Año Nuevo", "estilo": opcional (ver estilos.py)}
El diseño se alterna solo: un día el oscuro y otro el claro (estilos.py).
Escenas: gancho (3 s) → 1 vale por idea (2,6 s c/u) → cierre con llamada a crear el vale (4 s).
Todo el texto queda en la zona segura de Reels (sin tapar con los botones de Instagram)
y centrado, para que el recorte 3:4 de la cuadrícula del perfil también se lea.
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.join(AQUI, 'fuentes')
TINTA = (13, 10, 28)
LIMA = (198, 255, 61)
ROSA = (255, 61, 154)
VIOLETA = (122, 59, 255)
BLANCO = (255, 255, 255)
SUAVE = (200, 194, 228)


def fuente(nombre, tam, peso):
    f = ImageFont.truetype(os.path.join(FUENTES, nombre), tam)
    try:
        f.set_variation_by_name(peso)
    except Exception:
        pass
    return f


def UNB(t, p='Black'): return fuente('Unbounded[wght].ttf', t, p)
def MAN(t, p='Bold'): return fuente('Manrope[wght].ttf', t, p)
def SER(t): return ImageFont.truetype(os.path.join(FUENTES, 'InstrumentSerif-Italic.ttf'), t)


def lineas(txt, f, ancho):
    out, l = [], ''
    for p in txt.split():
        prueba = p if not l else l + ' ' + p
        if f.getlength(prueba) > ancho and l:
            out.append(l); l = p
        else:
            l = prueba
    if l: out.append(l)
    return out


def ajusta(txt, nombre_f, tams, ancho, max_l, peso='Black'):
    for t in tams:
        f = fuente(nombre_f, t, peso)
        ls = lineas(txt, f, ancho)
        if len(ls) <= max_l: return f, ls, t
    return f, ls, t


def fondo():
    im = Image.new('RGB', (W, H), TINTA)
    capa = Image.new('RGB', (W // 4, H // 4), TINTA)
    d = ImageDraw.Draw(capa)
    for (x, y, r, c) in [(250, 40, 150, VIOLETA), (20, 420, 140, ROSA), (240, 470, 90, (43, 75, 255))]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v * .55 + TINTA[i] * .45) for i, v in enumerate(c)))
    capa = capa.filter(ImageFilter.GaussianBlur(60)).resize((W, H), Image.BICUBIC)
    return np.asarray(capa, dtype=np.uint8).copy()


def texto_rgba(ls, f, color, interl, centrado=True, ancho=None, resalta=None):
    alto = int(f.size * interl)
    ancho = ancho or int(max(f.getlength(l) for l in ls)) + 20
    im = Image.new('RGBA', (ancho, alto * len(ls) + int(f.size * .35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(ls):
        x = (ancho - f.getlength(l)) / 2 if centrado else 0
        d.text((x, i * alto), l, font=f, fill=color)
    return im


def pildora(txt, f, bg, fg, padx=40, pady=22):
    w = int(f.getlength(txt)) + 2 * padx
    h = int(f.size * 1.25) + 2 * pady
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=bg)
    d.text((padx, pady - f.size * .08), txt, font=f, fill=fg)
    return im


def vale(idea, n, total):
    """Tarjeta tipo vale: 'VALE POR' + la idea en grande."""
    cw, ch = 900, 1060
    im = Image.new('RGBA', (cw + 40, ch + 40), (0, 0, 0, 0))
    sombra = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([30, 36, cw + 20, ch + 26], 56, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sombra.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    x0, y0 = 10, 10
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 56, fill=BLANCO)
    d.rounded_rectangle([x0 + 22, y0 + 22, x0 + cw - 22, y0 + ch - 22], 40, outline=LIMA, width=10)
    # cabecera
    f = UNB(44, 'Bold')
    d.text((x0 + 80, y0 + 90), 'VALE POR', font=f, fill=VIOLETA)
    fn = MAN(36, 'ExtraBold')
    t = f'{n}/{total}'
    d.text((x0 + cw - 80 - fn.getlength(t), y0 + 96), t, font=fn, fill=(150, 144, 178))
    # idea
    fi, ls, tam = ajusta(idea, 'Unbounded[wght].ttf', [96, 88, 80, 72, 66, 60], cw - 160, 5)
    alto = int(tam * 1.18)
    bloque = alto * len(ls)
    y = y0 + 200 + (600 - bloque) / 2
    for l in ls:
        d.text((x0 + 80, y), l, font=fi, fill=TINTA); y += alto
    # pie del vale: línea punteada + De / Para
    yp = y0 + ch - 230
    for x in range(x0 + 80, x0 + cw - 80, 34):
        d.line([x, yp, x + 18, yp], fill=(210, 206, 228), width=5)
    fp = MAN(38, 'Bold')
    d.text((x0 + 80, yp + 50), 'Para: ______', font=fp, fill=(110, 104, 140))
    d.text((x0 + cw / 2 + 20, yp + 50), 'De: ______', font=fp, fill=(110, 104, 140))
    return im


def ease(t):  # easeOutBack suave
    t = max(0.0, min(1.0, t)); c = 1.4
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def suave(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def pega(base, capa, x, y, alfa=1.0, angulo=0.0, escala=1.0):
    if alfa <= 0: return
    if escala != 1.0:
        capa = capa.resize((max(1, int(capa.width * escala)), max(1, int(capa.height * escala))), Image.BILINEAR)
    if angulo:
        capa = capa.rotate(angulo, resample=Image.BICUBIC, expand=True)
    if alfa < 1.0:
        a = capa.getchannel('A').point(lambda v: int(v * alfa))
        capa = capa.copy(); capa.putalpha(a)
    base.alpha_composite(capa, (int(x - capa.width / 2), int(y - capa.height / 2)))


def musica(ruta, dur, bpm=112, tono=1.0):
    """Base instrumental propia (sin derechos): acordes suaves + ritmo ligero a 112 bpm."""
    sr = 44100
    n = int(sr * dur)
    t = np.arange(n) / sr
    out = np.zeros(n, dtype=np.float32)
    beat = 60 / bpm
    acordes = [[261.63, 329.63, 392.00], [196.00, 246.94, 392.00], [220.00, 261.63, 329.63], [174.61, 220.00, 349.23]]
    acordes = [[f * tono for f in a] for a in acordes]
    compas = beat * 4
    for i in range(int(dur / compas) + 1):
        ac = acordes[i % 4]
        for k in range(8):  # corcheas arpegiadas
            t0 = i * compas + k * beat / 2
            s0 = int(t0 * sr)
            if s0 >= n: break
            m = min(n - s0, int(sr * .6))
            tt = np.arange(m) / sr
            f = ac[k % 3] * (2 if k in (3, 7) else 1)
            nota = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 6)
            out[s0:s0 + m] += .10 * nota
        s0 = int(i * compas * sr); m = min(n - s0, int(sr * compas))
        if m > 0:
            tt = np.arange(m) / sr
            pad = sum(np.sin(2 * np.pi * f / 2 * tt) for f in ac) * (1 - np.exp(-tt * 3)) * np.exp(-tt * .4)
            out[s0:s0 + m] += .05 * pad
    for b in range(int(dur / beat) + 1):  # bombo y palmas
        s0 = int(b * beat * sr)
        if s0 >= n: break
        m = min(n - s0, int(sr * .25)); tt = np.arange(m) / sr
        out[s0:s0 + m] += .32 * np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14)
        if b % 2 == 1:
            m2 = min(n - s0, int(sr * .12)); tt2 = np.arange(m2) / sr
            out[s0:s0 + m2] += .06 * np.random.default_rng(b).standard_normal(m2) * np.exp(-tt2 * 40)
    env = np.minimum(1, np.minimum(t / .3, (dur - t) / 1.2))
    out *= env
    out /= max(1e-6, np.abs(out).max()) / .7
    pcm = (out * 32767).astype(np.int16)
    with wave.open(ruta, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


def exporta(cuadro, dur, salida, portada=None, bpm=112, tono=1.0):
    tmp = salida + '.wav'
    nfr = int(dur * FPS)
    musica(tmp, dur, bpm, tono)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-i', tmp, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                           '-profile:v', 'high', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', salida],
                          stdin=subprocess.PIPE)
    for i in range(nfr):
        ff.stdin.write(cuadro(i).tobytes())
    ff.stdin.close(); ff.wait()
    os.remove(tmp)
    if portada:  # portada: el gancho completo
        cuadro(int(2.0 * FPS)).save(portada, quality=90)
    print(f'{salida}: {dur:.1f} s, {nfr} cuadros')


def main():
    datos = json.load(open(sys.argv[1], encoding='utf-8'))
    salida = sys.argv[2]
    portada = sys.argv[3] if len(sys.argv) > 3 else None
    ideas = [i.strip() for i in datos['ideas'] if i.strip()][:4]
    ideas = [i[0].lower() + i[1:] if i[:2] != i[:2].upper() else i for i in ideas]
    etiqueta = datos.get('etiqueta', 'Ideas de regalo').upper()

    import estilos
    nombre = estilos.elige(datos)
    if nombre != 'noche':
        datos['ideas'] = ideas
        st = estilos.crea(nombre, datos)
        dur = estilos.T_G + estilos.T_V * len(ideas) + estilos.T_C
        exporta(lambda i: st.frame(i / FPS).convert('RGB'), dur, salida, portada, *st.musica)
        print('estilo:', nombre)
        return

    BG = fondo()
    # --- capas
    fg, lg, _ = ajusta(datos['gancho'], 'Unbounded[wght].ttf', [112, 104, 96, 88, 80], W - 160, 5)
    gancho = [texto_rgba([l], fg, BLANCO, 1.2, ancho=W - 120) for l in lg]
    eti = pildora(etiqueta, MAN(40, 'ExtraBold'), LIMA, TINTA)
    sigue = texto_rgba(['Ideas que caben en un vale ↓'], MAN(46, 'Bold'), SUAVE, 1.2)
    vales = [vale(i, k + 1, len(ideas)) for k, i in enumerate(ideas)]
    c1 = texto_rgba(['Escríbelo en', 'un vale'], UNB(104), BLANCO, 1.18)
    c2 = texto_rgba(['gratis'], SER(190), LIMA, 1.0)
    c3 = texto_rgba(['Imprímelo o mándalo', 'por WhatsApp'], MAN(54, 'Bold'), SUAVE, 1.3)
    boton = pildora('regalavale.es', UNB(70, 'Black'), LIMA, TINTA, padx=60, pady=34)
    c4 = texto_rgba(['Enlace en la bio'], MAN(44, 'ExtraBold'), BLANCO, 1.2)

    T_G, T_V, T_C = 3.2, 2.7, 4.3
    dur = T_G + T_V * len(vales) + T_C
    nfr = int(dur * FPS)

    def escena_gancho(img, t):
        # Gancho y etiqueta visibles desde el primer cuadro: Instagram usa el
        # cuadro 0 como portada si no se le da otra (Yolanda: siempre portada).
        pega(img, eti, W / 2, 560, 1.0)
        alto = int(fg.size * 1.2)
        y0 = 960 - alto * len(gancho) / 2 + alto / 2
        for i, g in enumerate(gancho):
            pega(img, g, W / 2, y0 + i * alto, 1.0)
        p = (t - 1.0) / .5
        pega(img, sigue, W / 2, 960 + alto * len(gancho) / 2 + 130, suave(p))

    def escena_vale(img, t, k):
        v = vales[k]
        e = ease(t / .55)
        x = W / 2 + (1 - e) * 900
        ang = (-3 if k % 2 else 3) * e + (1 - e) * 12
        salida_p = suave((t - (T_V - .3)) / .3)
        x -= salida_p * 1000
        pega(img, v, x, 980, 1.0, ang)

    def escena_cierre(img, t):
        pega(img, c1, W / 2, 640 + 50 * (1 - suave(t / .4)), suave(t / .4))
        p = (t - .35) / .5
        pega(img, c2, W / 2, 900, suave(p), 0, .6 + .4 * ease(p))
        pega(img, c3, W / 2, 1110, suave((t - .8) / .4))
        p = (t - 1.2) / .5
        lat = 1 + .04 * math.sin(max(0, t - 1.7) * 2 * math.pi / 1.1) if t > 1.7 else ease(p)
        pega(img, boton, W / 2, 1330, suave(p), 0, max(.01, lat))
        pega(img, c4, W / 2, 1470, suave((t - 1.6) / .4))

    def cuadro(i):
        t = i / FPS
        img = Image.fromarray(BG).convert('RGBA')
        if t < T_G:
            escena_gancho(img, t)
        elif t < T_G + T_V * len(vales):
            k = int((t - T_G) // T_V)
            escena_vale(img, t - T_G - k * T_V, k)
        else:
            escena_cierre(img, t - T_G - T_V * len(vales))
        return img.convert('RGB')

    exporta(cuadro, dur, salida, portada)


if __name__ == '__main__':
    sys.modules['reel_blog'] = sys.modules['__main__']
    main()
