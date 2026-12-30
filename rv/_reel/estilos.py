"""Diseños de los Reels y carruseles de @regalavale.es (Yolanda, 30/12/2026: uno nuevo que se alterne con el actual).

Un día sale «noche» (el de siempre, en reel_blog.py/carrusel_blog.py) y al siguiente «dia» (claro, aquí).
Se puede forzar uno con "estilo" en datos.json.
Escenario de 1080x1230: oy=270 en el Reel (1920) y oy=60 en el carrusel (1350).
Con t grande la escena está terminada (eso usa el carrusel); el gancho se ve completo desde t=0 (portada).
"""
import datetime, math, os, re, unicodedata
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import reel_blog as R

ORDEN = ['noche', 'dia']  # noche = diseño de siempre; dia = el claro
W = 1080
T_G, T_V, T_C = 3.2, 2.7, 4.3
FIN = 99.0
TINTA, LIMA, ROSA, VIOLETA, BLANCO = R.TINTA, R.LIMA, R.ROSA, R.VIOLETA, R.BLANCO
UNBF = 'Unbounded[wght].ttf'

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
        self.prepara()

    def nuevo(self): return self.bg.copy()

    def frame(self, t):
        if t < T_G: return self.escena(0, t)
        k = int((t - T_G) // T_V)
        if k < self.n: return self.escena(k + 1, t - T_G - k * T_V)
        return self.escena(self.n + 1, t - T_G - self.n * T_V)


# ------------------------------------------------------------------ DÍA
class Dia(Estilo):
    """Hermano claro del diseño actual: mismas letras, colores y vale, con fondo claro,
    texto a la izquierda y el vale troquelado con el icono de la idea (como el de la web)."""
    musica = (112, 1.122)
    CLARO = (246, 243, 255)

    def prepara(self):
        H = self.H; oy = self.oy
        g = Image.new('RGB', (W // 4, H // 4), self.CLARO); d = ImageDraw.Draw(g); h4 = H // 4
        for x, y, r, c in [(255, 20, 120, (196, 170, 255)), (5, h4 - 50, 120, (255, 186, 220)), (250, h4 - 10, 90, (190, 205, 255))]:
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        self.bg = g.filter(ImageFilter.GaussianBlur(50)).resize((W, H), Image.BICUBIC).convert('RGBA')
        if self.car: ImageDraw.Draw(self.bg).text((80, 70), 'regalavale.es', font=R.UNB(34, 'Bold'), fill=VIOLETA)
        # gancho: a la izquierda, con la última línea subrayada en lima
        s = self.nuevo(); d = ImageDraw.Draw(s)
        f, ls = ajusta(self.gancho, UNBF, rango(118, 60), 920, 7, 640 if self.car else 700, 1.16)
        alto = len(ls) * f.size * 1.16; y = oy + (225 + (650 - alto) / 2 if self.car else 130 + (720 - alto) / 2)
        s.alpha_composite(R.pildora(self.eti, R.MAN(40, 'ExtraBold'), VIOLETA, BLANCO), (80, int(y - 125)))
        yl = y + alto - f.size * .02; w = f.getlength(ls[-1])
        t = Image.new('RGBA', (W * 2, 140), LIMA + (0,)); dt = ImageDraw.Draw(t)
        pts = [(2 * (80 + w * q / 60), 70 + 14 * math.sin(q / 60 * 9.5)) for q in range(61)]
        dt.line(pts, fill=(170, 235, 20, 255), width=36, joint='curve')
        for q in (pts[0], pts[-1]): dt.ellipse([q[0] - 18, q[1] - 18, q[0] + 18, q[1] + 18], fill=(170, 235, 20, 255))
        s.alpha_composite(t.resize((W, 70), Image.LANCZOS), (0, int(yl - 35)))
        bloque(d, 80, y, ls, f, TINTA, 1.16)
        self.s0 = s
        self.guia = R.texto_rgba(['Desliza: ideas que', 'caben en un vale →'] if self.car else ['Ideas que caben', 'en un vale ↓'], R.MAN(48, 'ExtraBold'), (92, 84, 128), 1.25, centrado=False)
        self.regalo = con_sombra(icono('1f381', 300), 16, 16, 70)
        self.vales = [self.vale(i) for i in range(self.n)]
        # cierre
        s = self.nuevo(); d = ImageDraw.Draw(s)
        bloque(d, 80, oy + 110, ['Escríbelo', 'en un vale'], R.UNB(112), TINTA, 1.14)
        d.text((74, oy + 345), 'gratis', font=R.SER(250), fill=VIOLETA)
        bloque(d, 80, oy + 680, ['Imprímelo o mándalo', 'por WhatsApp'], R.MAN(56), (92, 84, 128), 1.3)
        d.text((90, oy + 1075), 'Enlace en la bio', font=R.MAN(46, 'ExtraBold'), fill=TINTA)
        self.s9 = s; self.boton = R.pildora('regalavale.es', R.UNB(74), LIMA, TINTA, 60, 36)

    def vale(self, i):
        cw, ch, corte = 900, 1060, 410
        g = Image.new('RGBA', (cw, ch), BLANCO + (255,)); d = ImageDraw.Draw(g)
        for y in range(corte):
            for_x = y / corte; d.line([0, y, cw, y], fill=tuple(int(VIOLETA[j] + ((226, 70, 190)[j] - VIOLETA[j]) * for_x) for j in range(3)) + (255,))
        luz = Image.new('RGBA', (cw, corte), (0, 0, 0, 0)); dl = ImageDraw.Draw(luz)
        dl.ellipse([cw / 2 - 210, -10, cw / 2 + 210, 410], fill=(255, 255, 255, 38)); dl.ellipse([640, -130, 980, 210], fill=(255, 255, 255, 24)); dl.ellipse([-120, 230, 160, 510], fill=(255, 255, 255, 24))
        g.alpha_composite(luz); ic = con_sombra(icono(self.ic[i], 290), 14, 14, 90)
        g.alpha_composite(ic, (cw // 2 - ic.width // 2, corte // 2 - ic.height // 2))
        for x in range(50, cw - 50, 34): d.line([x, corte, x + 18, corte], fill=(200, 190, 235), width=6)
        d.text((80, corte + 55), 'VALE POR', font=R.UNB(44, 'Bold'), fill=VIOLETA)
        fn = R.MAN(36, 'ExtraBold'); t = f'{i + 1}/{self.n}'; d.text((cw - 80 - fn.getlength(t), corte + 61), t, font=fn, fill=(150, 144, 178))
        f, ls = ajusta(self.ideas[i], UNBF, rango(90, 50), cw - 150, 4, 370, 1.14)
        bloque(d, 80, corte + 130 + (370 - len(ls) * f.size * 1.14) / 2, ls, f, TINTA, 1.14)
        fp = R.MAN(38); d.text((80, ch - 110), 'Para: ______', font=fp, fill=(110, 104, 140)); d.text((cw / 2 + 20, ch - 110), 'De: ______', font=fp, fill=(110, 104, 140))
        m = Image.new('L', (cw * 2, ch * 2), 0); dm = ImageDraw.Draw(m)
        dm.rounded_rectangle([0, 0, cw * 2 - 1, ch * 2 - 1], 112, fill=255)
        for x in (0, cw * 2): dm.ellipse([x - 76, corte * 2 - 76, x + 76, corte * 2 + 76], fill=0)
        g.putalpha(m.resize((cw, ch), Image.LANCZOS))
        return con_sombra(g, 20, 22, 90, 60)

    def escena(self, k, t):
        oy = self.oy
        if k == 0:
            img = self.s0.copy()
            fl = 0 if t >= FIN else 12 * math.sin(t * 3)
            R.pega(img, self.regalo, 850, oy + 1040 + fl, 1, -6)
            R.pega(img, self.guia, 80 + self.guia.width / 2, oy + 1050, 1)
            return img
        if k <= self.n:
            img = self.nuevo(); e = R.ease(t / .55); s = R.suave((t - T_V + .3) / .3) if t < FIN else 0
            R.pega(img, self.vales[k - 1], W / 2, oy + (655 if self.car else 660) + (1 - e) * 1100 - s * 1700, 1, (-2 if k % 2 else 2) * e)
            return img
        img = self.s9.copy(); p = min(1, t / .6)
        R.pega(img, self.regalo, 850, oy + 560, 1, 8, max(.05, R.ease(p)))
        q = 1 + .04 * math.sin(max(0, t - .8) * 5.7) if t < FIN else 1
        R.pega(img, self.boton, 80 + self.boton.width / 2, oy + 960, 1, 0, q)
        return img


CLASES = {'dia': Dia}


def elige(datos):
    e = datos.get('estilo')
    if e in CLASES or e == 'noche': return e
    hoy = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
    return ORDEN[hoy.date().toordinal() % len(ORDEN)]


def crea(nombre, datos, carrusel=False):
    return CLASES[nombre](datos, 1350 if carrusel else 1920, 60 if carrusel else 270, carrusel)
