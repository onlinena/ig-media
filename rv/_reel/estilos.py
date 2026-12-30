"""Estilos visuales de los Reels y carruseles de @regalavale.es (Yolanda, 30/12/2026: que no sean todos iguales).

Cinco estilos que rotan solos por fecha (cada día uno distinto): chat, rasca, color, ticket, nevera.
Se puede forzar uno con "estilo" en datos.json; "noche" es el diseño antiguo.
Cada estilo dibuja en un escenario de 1080x1230: oy=270 en el Reel (1920) y oy=60 en el carrusel (1350).
Con t grande la escena está terminada (eso usa el carrusel); el gancho se ve completo desde t=0 (portada).
"""
import datetime, math, os, random, re, unicodedata
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import reel_blog as R

ORDEN = ['chat', 'color', 'nevera', 'rasca', 'ticket']
W = 1080
T_G, T_V, T_C = 3.2, 2.7, 4.3
FIN = 99.0
TINTA, LIMA, ROSA, VIOLETA, BLANCO = R.TINTA, R.LIMA, R.ROSA, R.VIOLETA, R.BLANCO
UNBF, MANF, MONO, MANO = 'Unbounded[wght].ttf', 'Manrope[wght].ttf', 'SpaceMono-Bold.ttf', 'CaveatBrush-Regular.ttf'

# palabra de la idea -> icono de la propia web
ICONOS = [
    ('zoo|perro|mascota|gato|animal', '1f436'),
    ('desayun|cafe|merienda|brunch|chocolate con', '2615'), ('pizza', '1f355'), ('sushi|japones', '1f363'),
    ('peli|cine|serie', '1f3ac'), ('concierto|musica|guitarra', '1f3b8'), ('karaoke|cantar', '1f3a4'),
    ('teatro|musical|espectaculo|monologo', '1f3ad'), ('masaje|spa|relax|balneario', '1f486'),
    ('manicura|unas', '1f485'), ('peluqueria|corte de pelo', '1f487'), ('yoga|meditacion|calma|siesta', '1f9d8'),
    ('bici', '1f6b4'), ('futbol|partido', '26bd'), ('piscina|nadar|surf|natacion', '1f3ca'), ('playa', '1f3d6'),
    ('montana|ruta|sender|excursion|camin|pase', '1f3d4'), ('viaje|vuelo|avion', '2708'),
    ('escapada|coche|carretera|chofer|llevar', '1f697'), ('compras|tienda', '1f6cd'),
    ('tarta|cumple', '1f382'), ('postre|reposteria|galleta|hornear|dulce', '1f9c1'), ('chocolate|bombon', '1f36b'),
    ('vino|bodega|cata', '1f377'), ('brindis|cana|copa|aperitivo|vermut|cava', '1f942'),
    ('cena|comida|cocin|restaurante|paella|menu|comer|almuerzo', '1f35d'),
    ('foto|album', '1f4f8'), ('pint|dibuj|manualidad|ceramica|taller', '1f3a8'), ('videojuego|consola|partida', '1f3ae'),
    ('juego|dardos|bolos|escape', '1f3af'), ('bebe|canguro|ninos|nietos', '1f476'), ('flores|ramo', '1f490'), ('jardin|planta', '1f338'),
    ('casa|limpi|habitacion|decor|pueblo|plancha|freg', '1f3e1'), ('noche|dormir|estrellas', '1f319'),
    ('curso|clase|estudi|aprender', '1f393'), ('beso|abrazo|amor|romant', '2764'),
    ('navidad', '1f384'), ('dia|tarde|deseo', '2b50')]


def limpia(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')


def elige_iconos(ideas):
    usados = []
    for idea in ideas:
        s = limpia(idea)
        c = [i for p, i in ICONOS if re.search(r'\b(' + p + ')', s)]
        libres = [i for i in c + ['1f381', '2b50', '2764', '1f338'] if i not in usados]
        usados.append(libres[0])
    return usados


def icono(cod, tam):
    im = Image.open(os.path.join(R.AQUI, 'iconos', cod + '.webp')).convert('RGBA')
    return im.resize((tam, tam), Image.LANCZOS)


def caja(w, h, r, fill, borde=None, ancho=0):
    """Rectángulo redondeado con bordes suaves (dibujado al doble)."""
    im = Image.new('RGBA', (w * 2, h * 2), tuple(fill[:3]) + (0,))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=fill, outline=borde, width=ancho * 2)
    return im.resize((w, h), Image.LANCZOS)


def con_sombra(im, dy=16, blur=18, a=80, m=50):
    out = Image.new('RGBA', (im.width + 2 * m, im.height + 2 * m), (0, 0, 0, 0))
    s = Image.new('RGBA', im.size, (20, 10, 40, 255)); s.putalpha(im.getchannel('A').point(lambda v: v * a // 255))
    out.paste(s, (m, m + dy))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (m, m))
    return out


def ajusta(txt, nf, tams, ancho, max_l, alto=None, inter=1.18, peso='Black'):
    """Mayor tamaño en que el texto cabe a lo ancho (sin partir palabras) y a lo alto."""
    for t in tams:
        f = R.fuente(nf, t, peso); ls = R.lineas(txt, f, ancho)
        if len(ls) <= max_l and max(f.getlength(l) for l in ls) <= ancho and (not alto or len(ls) * t * inter <= alto):
            break
    return f, ls


def bloque(d, x, y, ls, f, color, inter=1.18, centro=None):
    for l in ls:
        d.text((x if centro is None else centro - f.getlength(l) / 2, y), l, font=f, fill=color)
        y += f.size * inter
    return y


def rango(a, b, p=6): return list(range(a, b - 1, -p))


class Estilo:
    musica = (112, 1.0)

    def __init__(self, datos, H, oy, carrusel):
        self.H, self.oy, self.car = H, oy, carrusel
        self.gancho = datos['gancho']; self.ideas = datos['ideas']; self.n = len(self.ideas)
        self.eti = datos.get('etiqueta', 'Ideas de regalo').upper()
        self.ic = datos.get('iconos') or elige_iconos(self.ideas)
        self.sigue = 'Desliza →' if carrusel else ''
        self.prepara()

    def nuevo(self): return self.bg.copy()

    def frame(self, t):
        if t < T_G: return self.escena(0, t)
        k = int((t - T_G) // T_V)
        if k < self.n: return self.escena(k + 1, t - T_G - k * T_V)
        return self.escena(self.n + 1, t - T_G - self.n * T_V)


# ------------------------------------------------------------------ 1. CHAT
class Chat(Estilo):
    """Conversación de móvil: el gancho llega como mensaje y cada idea es una respuesta."""
    musica = (104, 1.0)

    def burbuja(self, w, h, color, mia):
        im = Image.new('RGBA', (w + 40, h), color[:3] + (0,))
        im.alpha_composite(caja(w, h, 54, color), (0 if mia else 40, 0))
        g = Image.new('RGBA', (160, 160), color[:3] + (0,)); d = ImageDraw.Draw(g)
        d.polygon([(0, 40), (156, 156), (0, 156)] if mia else [(160, 40), (4, 156), (160, 156)], fill=color)
        g = g.resize((80, 80), Image.LANCZOS)
        im.alpha_composite(g, (w - 41, h - 80) if mia else (0, h - 80))
        return im

    def prepara(self):
        H = self.H
        self.bg = Image.new('RGBA', (W, H), (233, 226, 250, 255))
        d = ImageDraw.Draw(self.bg)
        rnd = random.Random(4)
        for y in range(60, H, 150):
            for x in range(50 + (y // 150 % 2) * 75, W, 150):
                c = (218, 207, 245); q = rnd.randrange(3)
                if q == 0: d.ellipse([x, y, x + 22, y + 22], outline=c, width=5)
                elif q == 1: d.line([x, y + 11, x + 26, y + 11], fill=c, width=5); d.line([x + 13, y - 2, x + 13, y + 24], fill=c, width=5)
                else: d.rounded_rectangle([x, y, x + 24, y + 18], 5, outline=c, width=5)
        # cabecera del chat
        ha = self.oy + 130
        cab = Image.new('RGBA', (W, ha), VIOLETA + (255,)); d = ImageDraw.Draw(cab)
        cab.alpha_composite(caja(104, 104, 52, BLANCO + (255,)), (70, ha - 122))
        cab.alpha_composite(icono('1f381', 76), (84, ha - 110))
        d.text((204, ha - 120), self.eti.capitalize() if len(self.eti) > 4 else self.eti, font=R.UNB(42, 'Bold'), fill=BLANCO)
        d.text((204, ha - 62), 'regalavale.es', font=R.MAN(34), fill=(225, 212, 255))
        self.cab = cab
        # mensajes: (capa, x, y, alto)
        self.msg = []; y = 0
        f, ls = ajusta(self.gancho, MANF, rango(112, 76), 780, 7, 760, 1.14, 'ExtraBold')
        w = int(max(f.getlength(l) for l in ls)) + 110; h = int(len(ls) * f.size * 1.14) + 110
        b = self.burbuja(w, h, BLANCO + (255,), False); bloque(ImageDraw.Draw(b), 95, 42, ls, f, TINTA, 1.14)
        self.msg.append((con_sombra(b, 6, 10, 45), 40, y, h)); y += h + 60
        for i, idea in enumerate(self.ideas):
            f, ls = ajusta(idea, UNBF, rango(74, 44), 570, 5, 420)
            w = 880; h = max(330, int(len(ls) * f.size * 1.18) + 175)
            b = self.burbuja(w, h, (92, 40, 214, 255), True); d = ImageDraw.Draw(b)
            d.text((54, 44), 'VALE POR', font=R.UNB(38, 'Bold'), fill=LIMA)
            bloque(d, 54, 108, ls, f, BLANCO)
            b.alpha_composite(icono(self.ic[i], 200), (w - 230, (h - 200) // 2))
            self.msg.append((con_sombra(b, 6, 10, 45), W - w - 70, y, h)); y += h + (90 if i < self.n - 1 else 70)
        w, h = 880, 700
        b = self.burbuja(w, h, BLANCO + (255,), False); d = ImageDraw.Draw(b)
        bloque(d, 95, 50, ['Escríbelo en', 'un vale'], R.UNB(80), TINTA)
        d.text((95 + R.UNB(80).getlength('un vale '), 116), 'gratis', font=R.SER(130), fill=VIOLETA)
        bloque(d, 95, 280, ['Imprímelo o mándalo', 'por WhatsApp.'], R.MAN(52), (90, 84, 120), 1.3)
        b.alpha_composite(caja(w - 100, 200, 40, LIMA + (255,)), (90, 460))
        fu = R.UNB(64); d.text((90 + (w - 100 - fu.getlength('regalavale.es')) / 2, 486), 'regalavale.es', font=fu, fill=TINTA)
        fe = R.MAN(40, 'ExtraBold'); d.text((90 + (w - 100 - fe.getlength('Enlace en la bio')) / 2, 582), 'Enlace en la bio', font=fe, fill=TINTA)
        self.msg.append((con_sombra(b, 6, 10, 45), 40, y, h))
        self.cora = con_sombra(caja(104, 84, 42, BLANCO + (255,)), 4, 6, 70, 20); self.cora.alpha_composite(icono('2764', 54), (45, 36))
        self.fin = R.pildora(self.sigue, R.MAN(42, 'ExtraBold'), TINTA, BLANCO) if self.car else None

    def vista(self, k):
        _, _, y, h = self.msg[k]
        return y + h / 2 - 680 if k == 0 else y + h - 1130

    def escena(self, k, t):
        img = self.nuevo()
        v = self.vista(k)
        if k: v = self.vista(k - 1) + (v - self.vista(k - 1)) * R.suave(t / .45)
        for i, (c, x, y, h) in enumerate(self.msg[:k + 1]):
            yy = self.oy + y - v
            if yy > self.H or yy + h < 0: continue
            p = 1 if i < k or k == 0 else max(0, min(1, (t - .1) / .3))
            if p <= 0: continue
            e = .7 + .3 * R.ease(p)
            R.pega(img, c, x + c.width / 2 - 50, yy - 50 + c.height / 2, p, 0, e if p < 1 else 1)
            if 0 < i <= self.n:
                q = 1 if i < k else (t - 1.1) / .3
                if q > 0: R.pega(img, self.cora, x + 90, yy + h + 8, 1, 0, max(.05, R.ease(q)))
        if k == 0 and not self.car and t > .9:  # escribiendo…
            _, _, y, h = self.msg[0]; yy = int(self.oy + y - v + h + 50)
            b = caja(210, 100, 50, (92, 40, 214, 255)); d = ImageDraw.Draw(b)
            for j in range(3):
                q = 6 * math.sin(t * 9 - j); d.ellipse([48 + j * 44, 38 + q, 72 + j * 44, 62 + q], fill=BLANCO)
            img.alpha_composite(b, (800, yy))
        img.alpha_composite(self.cab, (0, 0))
        if k == 0 and self.fin: R.pega(img, self.fin, W - 200, self.oy + 1150)
        return img


# ------------------------------------------------------------------ 2. COLOR
class Color(Estilo):
    """Bloques de color plano, icono gigante y letra enorme alineada a la izquierda."""
    musica = (120, 1.122)
    PALETA = [(LIMA, TINTA, VIOLETA), ((255, 122, 60), TINTA, BLANCO), ((57, 208, 230), TINTA, BLANCO),
              ((255, 170, 205), TINTA, (214, 20, 110)), ((255, 208, 50), TINTA, VIOLETA), (VIOLETA, BLANCO, LIMA)]

    def prepara(self):
        self.fondos = []; self.ico = [icono(c, 430) for c in self.ic]
        cols = [self.PALETA[0]] + self.PALETA[1:1 + self.n] + [self.PALETA[5]]
        for k, (bg, fg, ac) in enumerate(cols):
            im = Image.new('RGBA', (W, self.H), bg + (255,)); oy = self.oy
            cl = tuple(int(v + (255 - v) * .22) for v in bg)
            if 0 < k <= self.n:  # gran círculo claro tras el icono
                c = caja(980, 980, 490, cl + (255,)); im.alpha_composite(c, (330, oy + 130))
            d = ImageDraw.Draw(im)
            if k == 0:
                im.alpha_composite(R.pildora(self.eti, R.MAN(42, 'ExtraBold'), TINTA, LIMA), (80, oy + 30))
                f, ls = ajusta(self.gancho, UNBF, rango(124, 66), 920, 7, 720, 1.1)
                bloque(d, 80, oy + 165, ls, f, fg, 1.1)
            elif k <= self.n:
                d.text((80, oy + 20), 'Vale por', font=R.SER(150), fill=ac)
                f, ls = ajusta(self.ideas[k - 1], UNBF, rango(118, 60), 900, 5, 480, 1.1)
                bloque(d, 80, oy + 1190 - len(ls) * f.size * 1.1, ls, f, fg, 1.1)
                t = f'{k}/{self.n}'; fn = R.UNB(44, 'Bold'); d.text((1000 - fn.getlength(t), oy + 60), t, font=fn, fill=fg)
            else:
                bloque(d, 80, oy + 40, ['Escríbelo', 'en un vale'], R.UNB(118), fg, 1.12)
                d.text((74, oy + 280), 'gratis', font=R.SER(270), fill=ac)
                bloque(d, 80, oy + 640, ['Imprímelo o mándalo', 'por WhatsApp.'], R.MAN(58), (228, 216, 255), 1.3)
                im.alpha_composite(R.pildora('regalavale.es', R.UNB(74), LIMA, TINTA, 60, 38), (80, oy + 870))
                d.text((90, oy + 1080), 'Enlace en la bio', font=R.MAN(48, 'ExtraBold'), fill=fg)
            self.fondos.append(im)
        self.bg = self.fondos[0]
        self.regalo = icono('1f381', 330)

    def escena(self, k, t):
        img = self.fondos[k].copy(); oy = self.oy
        if k == 0:  # los iconos de las ideas asoman por debajo
            m = min(self.n, 4); s = 250
            for i in range(m):
                b = 14 * math.sin(max(0, t) * 5 + i * 1.3) if t < FIN else 0
                R.pega(img, self.ico[i], W * (i + .5) / m, oy + 1075 + b, 1, 0, s / 430)
        elif k <= self.n:
            p = min(1, (t - .15) / .6)
            if p > 0:
                fl = 12 * math.sin((t - .75) * 3) if .75 < t < FIN else 0
                R.pega(img, self.ico[k - 1], 700, oy + 445 + fl, 1, -6 * R.ease(p) + 25 * (1 - R.ease(p)), max(.05, R.ease(p)))
        else:
            p = min(1, (t - .4) / .6)
            if p > 0: R.pega(img, self.regalo, 845, oy + 500, 1, 8, max(.05, R.ease(p)))
        if k and t < .35:  # el color nuevo entra subiendo
            y = int(self.H * (1 - R.suave(t / .35)))
            ant = self.escena(k - 1, FIN); ant.paste(img.crop((0, 0, W, self.H - y)), (0, y)); img = ant
        return img


# ------------------------------------------------------------------ 3. NEVERA
class Nevera(Estilo):
    """Notas escritas a mano y pegadas con imanes en la puerta de la nevera."""
    musica = (96, .891)
    NOTAS = [(255, 225, 92), (255, 176, 203), (160, 228, 236), (196, 240, 130), (255, 196, 128), BLANCO]
    POS = [(0, 0, -2), (18, 26, 3), (-20, -8, -4), (16, 14, 2.5), (-12, 22, -3), (0, 0, 1.5)]

    def nota(self, col, w, h):
        im = Image.new('RGBA', (w, h), col + (255,)); d = ImageDraw.Draw(im)
        for y in range(h):  # sombreado suave hacia abajo
            q = 1 - .09 * max(0, (y / h - .55) / .45) ** 2
            d.line([0, y, w, y], fill=tuple(int(v * q) for v in col) + (255,))
        return im

    def iman(self, nota, cod=None, tam=170):
        """Nota con su imán: devuelve una capa mayor con el imán montado arriba."""
        s = con_sombra(nota, 18, 16, 95, 70)
        if cod:
            i = con_sombra(icono(cod, tam), 10, 8, 110, 20)
            s.alpha_composite(i, (s.width // 2 - i.width // 2, 2))
        return s

    def prepara(self):
        H = self.H
        bg = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(bg)
        for x in range(W):
            q = .5 + .5 * math.sin(x / W * math.pi * 1.15 + .25)
            d.line([x, 0, x, H], fill=(int(120 + 42 * q), int(178 + 34 * q), int(190 + 30 * q), 255))
        y = self.oy - 110 if not self.car else -60  # junta entre las dos puertas y tirador
        d.rectangle([0, y, W, y + 10], fill=(86, 138, 150)); d.rectangle([0, y + 10, W, y + 16], fill=(205, 236, 240))
        if not self.car:
            t = con_sombra(caja(40, 330, 20, (236, 246, 248, 255)), 8, 10, 110); bg.alpha_composite(t, (-8, y + 1290))
        self.bg = bg
        self.capas = []
        w, h = 890, 900
        n = self.nota(self.NOTAS[0], w, h); d = ImageDraw.Draw(n)
        f, ls = ajusta(self.gancho, MANO, rango(168, 96), w - 110, 6, h - 260, .98)
        y = 130 + (h - 230 - len(ls) * f.size * .98) / 2
        bloque(d, 0, y, ls, f, (40, 30, 60), .98, w / 2)
        fe = R.MAN(38, 'ExtraBold'); d.text((w / 2 - fe.getlength(self.eti) / 2, h - 80), self.eti, font=fe, fill=(150, 112, 0))
        self.capas.append(self.iman(n, '1f381'))
        for i, idea in enumerate(self.ideas):
            n = self.nota(self.NOTAS[1 + i], 830, 850); d = ImageDraw.Draw(n)
            fv = R.fuente(MANO, 84, ''); d.text((415 - fv.getlength('Vale por') / 2, 130), 'Vale por', font=fv, fill=(92, 40, 190))
            yy = 226; xs = [415 - 130 + a * 13 for a in range(21)]
            d.line([(x, yy + 6 * math.sin(a * .9)) for a, x in enumerate(xs)], fill=(92, 40, 190), width=7, joint='curve')
            f, ls = ajusta(idea, MANO, rango(158, 90), 720, 4, 440, .98)
            bloque(d, 0, 255 + (440 - len(ls) * f.size * .98) / 2, ls, f, (40, 30, 60), .98, 415)
            fp = R.fuente(MANO, 54, ''); d.text((60, 752), 'Para: ______', font=fp, fill=(70, 60, 95)); d.text((470, 752), 'De: ______', font=fp, fill=(70, 60, 95))
            self.capas.append(self.iman(n, self.ic[i]))
        n = self.nota(BLANCO, 890, 1000); d = ImageDraw.Draw(n)
        for y in range(180, 700, 78): d.line([0, y, 890, y], fill=(214, 226, 244), width=3)
        bloque(d, 0, 120, ['Escríbelo en', 'un vale gratis'], R.fuente(MANO, 156, ''), (40, 30, 60), 1.0, 445)
        bloque(d, 0, 475, ['Imprímelo o mándalo', 'por WhatsApp'], R.fuente(MANO, 84, ''), (92, 40, 190), 1.0, 445)
        b = R.pildora('regalavale.es', R.UNB(68), LIMA, TINTA, 52, 34); n.alpha_composite(b, (445 - b.width // 2, 700))
        fe = R.MAN(44, 'ExtraBold'); d.text((445 - fe.getlength('Enlace en la bio') / 2, 890), 'Enlace en la bio', font=fe, fill=TINTA)
        self.capas.append(self.iman(n, '2764'))
        self.fin = R.pildora(self.sigue, R.MAN(42, 'ExtraBold'), TINTA, BLANCO) if self.car else None

    def escena(self, k, t):
        img = self.nuevo(); cy = self.oy + 600
        for i in range(max(0, k - 2), k + 1):
            dx, dy, a = self.POS[i if i <= self.n else 5]
            if i < k: dx, dy, a = dx * 1.0, dy, a * 2.2
            if i == k and k:
                p = min(1, t / .28)
                R.pega(img, self.capas[i], W / 2 + dx, cy + dy, min(1, p * 2), a + 10 * (1 - R.suave(p)), 1 + .35 * (1 - R.suave(p)))
            else:
                R.pega(img, self.capas[i], W / 2 + dx, cy + dy, 1, a)
        if k == 0 and self.fin: R.pega(img, self.fin, W / 2, self.oy + 1170)
        return img


# ------------------------------------------------------------------ 4. RASCA
class Rasca(Estilo):
    """Tarjeta de rasca: la moneda descubre cada idea (como el vale sorpresa de la web)."""
    musica = (124, 1.0)
    CW, CH = 900, 900

    def prepara(self):
        H = self.H; cx, cy = W / 2, self.oy + 640
        g = Image.new('RGB', (W, H)); d = ImageDraw.Draw(g)
        A, B = (255, 46, 120), (255, 120, 40)
        for y in range(H):
            q = y / H; d.line([0, y, W, y], fill=tuple(int(A[i] + (B[i] - A[i]) * q) for i in range(3)))
        r = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(r)
        for a in range(0, 360, 20):
            p = [(cx + 2400 * math.cos(math.radians(a + z)), cy + 2400 * math.sin(math.radians(a + z))) for z in (0, 10)]
            dr.polygon([(cx, cy)] + p, fill=34)
        g.paste((255, 240, 160), (0, 0), r); self.bg = g.convert('RGBA')
        self.f_g, self.l_g = ajusta(self.gancho, UNBF, rango(116, 70), 900, 6, 640, 1.14)
        self.p_eti = R.pildora(self.eti, R.MAN(42, 'ExtraBold'), (255, 222, 60), TINTA)
        CW, CH = self.CW, self.CH
        cinta = Image.new('RGBA', (CW, 210), (0, 0, 0, 0)); cinta.alpha_composite(self.capa(CW, 210), (0, 0))
        m = Image.new('L', (CW, 210), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, CW - 1, 209], 40, fill=255); cinta.putalpha(m)
        f = R.UNB(56); s = 'RASCA Y MIRA' if not self.car else 'DESLIZA Y RASCA →'
        ImageDraw.Draw(cinta).text((CW / 2 - f.getlength(s) / 2, 66), s, font=f, fill=(78, 66, 120))
        self.cinta = con_sombra(cinta, 12, 14, 90)
        self.tarj = []
        for i, idea in enumerate(self.ideas):
            c = caja(CW, CH, 60, BLANCO + (255,)); d = ImageDraw.Draw(c)
            c.alpha_composite(icono(self.ic[i], 270), (CW // 2 - 135, 95))
            fv = R.UNB(44, 'Bold'); d.text((CW / 2 - fv.getlength('VALE POR') / 2, 385), 'VALE POR', font=fv, fill=(255, 46, 120))
            f, ls = ajusta(idea, UNBF, rango(86, 50), 700, 4, 330, 1.14)
            bloque(d, 0, 460 + (330 - len(ls) * f.size * 1.14) / 2, ls, f, TINTA, 1.14, CW / 2)
            self.tarj.append(c)
        self.manto = self.capa(CW, CH)
        f = R.UNB(70); d = ImageDraw.Draw(self.manto)
        for s, y in (('RASCA', 350), ('AQUÍ', 440)): d.text((CW / 2 - f.getlength(s) / 2, y), s, font=f, fill=(78, 66, 120))
        self.zona = Image.new('L', (CW, CH), 0); ImageDraw.Draw(self.zona).rounded_rectangle([40, 40, CW - 40, CH - 40], 36, fill=255)
        self.camino = [(150, 215), (735, 150), (140, 330), (770, 290), (155, 470), (745, 420), (135, 600), (765, 560), (160, 735), (740, 690), (300, 765)]
        mo = Image.new('RGBA', (400, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(mo)
        d.ellipse([4, 4, 396, 396], fill=(226, 160, 20)); d.ellipse([14, 8, 386, 380], fill=(255, 205, 60)); d.ellipse([54, 48, 346, 340], outline=(226, 160, 20), width=14)
        mo = mo.resize((200, 200), Image.LANCZOS); mo.alpha_composite(icono('2b50', 100), (50, 46)); self.moneda = con_sombra(mo, 10, 10, 110)
        self.sello = R.pildora('regalavale.es', R.UNB(72), LIMA, TINTA, 60, 36)
        rnd = random.Random(7)
        self.conf = [(rnd.uniform(0, 6.283), rnd.uniform(420, 1150), rnd.choice([LIMA, BLANCO, (255, 222, 60), VIOLETA, (57, 208, 230)]), rnd.uniform(14, 26), rnd.uniform(0, 3)) for _ in range(46)]

    def capa(self, w, h):
        im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im)
        for x in range(w + h):
            q = .5 + .5 * math.sin(x / 150)
            d.line([(x, 0), (x - h, h)], fill=(int(186 + 40 * q), int(178 + 42 * q), int(212 + 30 * q), 255), width=2)
        for y in range(30, h, 60):
            for x in range(30 + (y // 60 % 2) * 30, w, 60): d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255, 110))
        return im

    def rascado(self, p):
        """Máscara de lo que ya se ha rascado (p de 0 a 1) y posición de la moneda."""
        m = Image.new('L', (self.CW // 2, self.CH // 2), 0); d = ImageDraw.Draw(m)
        c = self.camino; tot = p * (len(c) - 1); r = 52; x = y = None
        for i in range(len(c) - 1):
            q = min(1, tot - i)
            if q <= 0: break
            (x0, y0), (x1, y1) = c[i], c[i + 1]
            x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            d.line([x0 / 2, y0 / 2, x / 2, y / 2], fill=255, width=2 * r)
            for a, b in ((x0, y0), (x, y)): d.ellipse([a / 2 - r, b / 2 - r, a / 2 + r, b / 2 + r], fill=255)
        return m.resize((self.CW, self.CH), Image.BILINEAR), (x or c[0][0], y or c[0][1])

    def confeti(self, img, cx, cy, t, hueco=0):
        if t <= 0: return
        d = ImageDraw.Draw(img); fijo = t > 20; t = .55 if fijo else t
        for a, v, c, s, g in self.conf:
            q = 1 - math.exp(-t * 3)
            x, y = cx + v * q * math.cos(a), cy + v * q * math.sin(a) * 1.05 + 260 * t * t
            if abs(x - cx) < hueco: continue
            an = g + t * 6; dx, dy = s * math.cos(an), s * math.sin(an)
            d.polygon([(x - dx, y - dy), (x + dy * .5, y - dx * .5), (x + dx, y + dy), (x - dy * .5, y + dx * .5)], fill=c)

    def escena(self, k, t):
        img = self.nuevo(); oy = self.oy; d = ImageDraw.Draw(img)
        if k == 0:
            alto = len(self.l_g) * self.f_g.size * 1.14; y = oy + 120 + (730 - alto) / 2
            R.pega(img, self.p_eti, W / 2, y - 45)
            bloque(d, 0, y + 25, self.l_g, self.f_g, BLANCO, 1.14, W / 2)
            R.pega(img, self.cinta, W / 2, oy + 1050)
            x = 880 + (0 if t >= FIN else 40 * math.sin(t * 7))
            R.pega(img, self.moneda, x, oy + 1165)
            return img
        cx, cy = W / 2, oy + 630
        if k <= self.n:
            p = R.suave((t - .25) / 1.0)
            c = self.tarj[k - 1].copy()
            m, (mx, my) = self.rascado(p)
            z = Image.composite(Image.new('L', m.size, 0), self.zona, m)
            c.paste(self.manto, (0, 0), z)
            e = R.ease(t / .3); a = 2 if k % 2 else -2
            if t > 1.0: self.confeti(img, cx, cy, t - 1.0)
            R.pega(img, con_sombra(c, 16, 16, 90), cx, cy + (1 - e) * 700, 1, a)
            if .2 < t < 1.4: R.pega(img, self.moneda, cx - 450 + mx, cy - 450 + my + max(0, t - 1.25) * 6000)
            return img
        self.confeti(img, cx, oy + 420, t, 440)
        def sube(p): return 40 * (1 - R.suave(p))
        y = oy + 130 + sube(t / .4)
        bloque(d, 0, y, ['Escríbelo en', 'un vale'], R.UNB(112), BLANCO, 1.14, W / 2)
        f = R.SER(250); d.text((W / 2 - f.getlength('gratis') / 2, oy + 370), 'gratis', font=f, fill=(255, 232, 90))
        bloque(d, 0, oy + 690, ['Imprímelo o mándalo', 'por WhatsApp'], R.MAN(58, 'ExtraBold'), BLANCO, 1.3, W / 2)
        s = 1 + .04 * math.sin(max(0, t - .8) * 5.7) if t < FIN else 1
        R.pega(img, self.sello, W / 2, oy + 960, 1, 0, s)
        f = R.MAN(48, 'ExtraBold'); d.text((W / 2 - f.getlength('Enlace en la bio') / 2, oy + 1065), 'Enlace en la bio', font=f, fill=BLANCO)
        return img


# ------------------------------------------------------------------ 5. TICKET
class Ticket(Estilo):
    """Un ticket de compra que se va imprimiendo: cada línea es una idea."""
    musica = (108, .944)
    PW = 900

    def prepara(self):
        H = self.H; V = (10, 92, 84)
        self.bg = Image.new('RGBA', (W, H), V + (255,)); d = ImageDraw.Draw(self.bg)
        for x in range(-H, W, 90): d.line([x, H, x + H, 0], fill=(14, 104, 95), width=26)
        self.hsec = []; secs = []; PW = self.PW; tin = (34, 32, 40); gris = (128, 124, 134)
        def M(t): return R.fuente(MONO, t, '')
        def raya(d, y): d.text((60, y), '-' * int((PW - 120) / M(44).getlength('-')), font=M(44), fill=gris)
        # gancho
        h = 1080; s = Image.new('RGBA', (PW, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
        f = R.UNB(54); d.text((PW / 2 - f.getlength('regalavale.es') / 2, 70), 'regalavale.es', font=f, fill=tin)
        f = M(40); x = self.eti; d.text((PW / 2 - f.getlength(x) / 2, 146), x, font=f, fill=gris); raya(d, 200)
        f, ls = ajusta(self.gancho, UNBF, rango(108, 60), PW - 120, 7, 640, 1.12)
        bloque(d, 60, 280 + (640 - len(ls) * f.size * 1.12) / 2, ls, f, tin, 1.12); raya(d, 950)
        secs.append(s)
        for i, idea in enumerate(self.ideas):
            f, ls = ajusta(idea, UNBF, rango(100, 56), PW - 120, 4, 420, 1.12)
            hb = int(len(ls) * f.size * 1.12); h = 150 + max(hb, 220) + 210
            s = Image.new('RGBA', (PW, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
            d.text((60, 30), f'1 x VALE POR', font=M(50), fill=(0, 128, 112)); t = f'{i + 1}/{self.n}'; d.text((PW - 60 - M(44).getlength(t), 34), t, font=M(44), fill=gris)
            bloque(d, 60, 120, ls, f, tin, 1.12)
            yb = h - 215; s.alpha_composite(icono(self.ic[i], 150), (PW - 220, yb))
            d.text((60, yb + 50), 'Cabe en un vale', font=M(40), fill=gris); raya(d, h - 60)
            secs.append(s)
        h = 1080; s = Image.new('RGBA', (PW, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
        bloque(d, 60, 60, ['Escríbelo', 'en un vale'], R.UNB(104), tin, 1.12)
        d.text((56, 270), 'gratis', font=R.SER(220), fill=(0, 128, 112))
        bloque(d, 60, 540, ['Imprímelo o mándalo', 'por WhatsApp'], M(56), tin, 1.25)
        b = R.pildora('regalavale.es', R.UNB(66), LIMA, TINTA, 54, 34); s.alpha_composite(b, (60, 710))
        d.text((66, 875), 'Enlace en la bio', font=M(46), fill=tin)
        rnd = random.Random(3); x = 60
        while x < PW - 70:
            a = rnd.choice([4, 4, 8, 12]); d.rectangle([x, 960, x + a, 1050], fill=tin); x += a + rnd.choice([5, 8, 12])
        secs.append(s)
        tot = sum(s.height for s in secs) + 60
        p = Image.new('RGBA', (PW, tot), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
        pts = [(i * 25, 26 if i % 2 else 0) for i in range(PW // 25 + 1)]
        d.polygon(pts + [(PW, tot), (0, tot)], fill=(253, 252, 247))
        y = 40; self.fin_y = []
        for s in secs: p.alpha_composite(s, (0, y)); y += s.height; self.fin_y.append(y)
        self.papel = p
        r = caja(1000, 150, 50, (28, 26, 38, 255)); d = ImageDraw.Draw(r); d.rounded_rectangle([40, 34, 960, 52], 9, fill=(6, 5, 12))
        d.ellipse([60, 88, 84, 112], fill=LIMA)
        f = R.MAN(40, 'ExtraBold'); x = 'Desliza →' if self.car else 'Imprimiendo ideas…'
        fin = r.copy(); ImageDraw.Draw(fin).text((110, 74), 'Listo para regalar', font=f, fill=(214, 208, 232)); self.maq_fin = con_sombra(fin, 14, 16, 120)
        d.text((110, 74), x, font=f, fill=(214, 208, 232)); self.maq = con_sombra(r, 14, 16, 120)
        self.sombra = Image.new('RGBA', (PW + 60, 10), (0, 0, 0, 60))

    def escena(self, k, t):
        img = self.nuevo(); slot = self.oy + 1125
        v = self.fin_y[k]
        if k:
            v0 = self.fin_y[k - 1]; p = min(1, t / .7); p = math.floor(p * 9) / 9 if p < 1 else 1  # a saltos, como una impresora
            v = v0 + (v - v0) * p
        top = slot - v; y0 = max(0, int(-top)); y1 = int(v)
        tr = self.papel.crop((0, y0, self.PW, y1)); y = int(max(0, top)); x = (W - self.PW) // 2
        s = Image.new('RGBA', (self.PW, tr.height), (0, 0, 0, 0)); s.putalpha(tr.getchannel('A').point(lambda q: q * 70 // 255))
        img.alpha_composite(s, (x + 16, y)); img.alpha_composite(tr, (x, y))
        R.pega(img, self.maq_fin if k > self.n else self.maq, W / 2, slot + 55)
        return img


CLASES = {'chat': Chat, 'color': Color, 'nevera': Nevera, 'rasca': Rasca, 'ticket': Ticket}


def elige(datos):
    e = datos.get('estilo')
    if e in CLASES or e == 'noche': return e
    hoy = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
    return ORDEN[hoy.date().toordinal() % len(ORDEN)]


def crea(nombre, datos, carrusel=False):
    return CLASES[nombre](datos, 1350 if carrusel else 1920, 60 if carrusel else 270, carrusel)
