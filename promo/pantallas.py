"""Pantallas, íconos y personajes de Warrior Kids en estilo flat, compartidos por los videos.

Cada pantalla sigue la estructura de las capturas reales de promo/capturas/ con datos ficticios.
Llama a set_scale(n) antes de dibujar para obtener imágenes n veces más grandes.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / 'node_modules' / '@expo-google-fonts'
LOGO = Image.open(ROOT / 'assets' / 'images' / 'wk-logo.png').convert('RGBA')

SS = 2  # sobremuestreo para que las formas planas tengan bordes limpios
OUT_SCALE = 1  # tamaño de salida de cada dibujo (1 = unidades lógicas)
LANCZOS = Image.Resampling.LANCZOS

# Paleta de la app (tema oscuro Tutor y paleta Niña) y del fondo del video.
NAVY, CARD, CARD2, INACTIVE = '#0B1728', '#172235', '#202D42', '#303D54'
AMBER, CYAN, TEXT, MUTED = '#F5A313', '#30C8F2', '#F1F5F9', '#94A3B8'
N_BG, N_BG2, N_CARD, N_PANEL = '#170F24', '#21152F', '#30203D', '#3B2948'
PINK, PINK_L, LILAC, N_TEXT, N_MUTED = '#F472B6', '#FDA4D5', '#A78BFA', '#FFF1F7', '#C4B5D0'
GOLD, GREEN, RED = '#FACC15', '#10B981', '#F87171'
CREAM, INK, FLOOR = '#FFF4D6', '#1F2A44', '#FFE3A3'

SW, SH = 360, 780  # pantalla del teléfono (proporción de 375x812)


@lru_cache(maxsize=None)
def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    files = {
        'fredoka': 'fredoka/700Bold/Fredoka_700Bold.ttf',
        'fredoka_sb': 'fredoka/600SemiBold/Fredoka_600SemiBold.ttf',
        'jak': 'plus-jakarta-sans/400Regular/PlusJakartaSans_400Regular.ttf',
        'jak_sb': 'plus-jakarta-sans/600SemiBold/PlusJakartaSans_600SemiBold.ttf',
        'jak_b': 'plus-jakarta-sans/700Bold/PlusJakartaSans_700Bold.ttf',
    }
    return ImageFont.truetype(str(FONT_DIR / files[kind]), size)




def set_scale(out_scale: float) -> None:
    """Dibuja todo a `out_scale` veces su tamaño lógico, con el doble de sobremuestreo."""
    global OUT_SCALE, SS
    OUT_SCALE = out_scale
    SS = max(2, round(2 * out_scale))


class Canvas:
    """Lienzo en unidades lógicas que dibuja a 2x y se reduce al final."""

    def __init__(self, w: int, h: int, bg=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.img = Image.new('RGBA', (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.img)

    def _b(self, x, y, w, h):
        return [x * SS, y * SS, (x + w) * SS, (y + h) * SS]

    def rr(self, x, y, w, h, r, fill=None, outline=None, width=0):
        self.d.rounded_rectangle(self._b(x, y, w, h), radius=r * SS, fill=fill, outline=outline, width=int(width * SS))

    def circle(self, cx, cy, r, fill=None, outline=None, width=0):
        self.d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill, outline=outline, width=int(width * SS))

    def ellipse(self, x, y, w, h, fill=None):
        self.d.ellipse(self._b(x, y, w, h), fill=fill)

    def line(self, pts, fill, width, round_caps=True):
        scaled = [(x * SS, y * SS) for x, y in pts]
        self.d.line(scaled, fill=fill, width=int(width * SS), joint='curve')
        if round_caps:
            for x, y in pts:
                self.circle(x, y, width / 2, fill=fill)

    def poly(self, pts, fill=None, outline=None, width=0):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill, outline=outline, width=int(width * SS))

    def arc(self, cx, cy, r, start, end, fill, width):
        self.d.arc([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], start, end, fill=fill, width=int(width * SS))

    def text(self, x, y, txt, kind, size, fill, anchor='la'):
        self.d.text((x * SS, y * SS), txt, font=font(kind, int(size * SS)), fill=fill, anchor=anchor)

    def width_of(self, txt, kind, size):
        return font(kind, int(size * SS)).getlength(txt) / SS

    def wrap(self, x, y, txt, kind, size, fill, maxw, lh, anchor='la'):
        words, line = txt.split(), ''
        for word in words:
            test = f'{line} {word}'.strip()
            if self.width_of(test, kind, size) > maxw and line:
                self.text(x, y, line, kind, size, fill, anchor)
                y += lh
                line = word
            else:
                line = test
        if line:
            self.text(x, y, line, kind, size, fill, anchor)
            y += lh
        return y

    def image(self, im, x, y, w, h):
        self.img.alpha_composite(im.resize((int(w * SS), int(h * SS)), LANCZOS), (int(x * SS), int(y * SS)))

    def done(self) -> Image.Image:
        return self.img.resize((round(self.w * OUT_SCALE), round(self.h * OUT_SCALE)), LANCZOS)


# ---------- Íconos planos (simplificados de los que usa la app) ----------

def icon(c: Canvas, name, cx, cy, s, col, width=2):
    h = s / 2
    if name == 'home':
        c.line([(cx - h, cy), (cx, cy - h), (cx + h, cy)], col, width)
        c.rr(cx - h * 0.7, cy - h * 0.1, h * 1.4, h * 1.05, 2, outline=col, width=width)
    elif name == 'recipes':
        c.line([(cx - h * 0.5, cy - h), (cx - h * 0.5, cy + h)], col, width)
        c.line([(cx - h * 0.85, cy - h), (cx - h * 0.85, cy - h * 0.2), (cx - h * 0.15, cy - h * 0.2), (cx - h * 0.15, cy - h)], col, width)
        c.line([(cx + h * 0.55, cy - h), (cx + h * 0.55, cy + h)], col, width)
        c.line([(cx + h * 0.55, cy - h), (cx + h * 0.9, cy - h * 0.2), (cx + h * 0.55, cy)], col, width)
    elif name == 'menu':
        c.rr(cx - h, cy - h * 0.8, s, s * 0.9, 3, outline=col, width=width)
        c.line([(cx - h, cy - h * 0.3), (cx + h, cy - h * 0.3)], col, width)
        c.text(cx, cy + h * 0.35, '12', 'jak_b', s * 0.4, col, 'mm')
    elif name == 'shield':
        c.poly([(cx, cy - h), (cx + h * 0.85, cy - h * 0.6), (cx + h * 0.7, cy + h * 0.4), (cx, cy + h),
                (cx - h * 0.7, cy + h * 0.4), (cx - h * 0.85, cy - h * 0.6)], outline=col, width=width)
    elif name == 'gear':
        for k in range(8):
            a = k * math.pi / 4
            c.line([(cx + math.cos(a) * h * 0.55, cy + math.sin(a) * h * 0.55), (cx + math.cos(a) * h * 0.95, cy + math.sin(a) * h * 0.95)], col, width * 1.6)
        c.circle(cx, cy, h * 0.62, outline=col, width=width)
        c.circle(cx, cy, h * 0.25, outline=col, width=width)
    elif name == 'trophy':
        c.d.chord([(cx - h * 0.7) * SS, (cy - h * 1.3) * SS, (cx + h * 0.7) * SS, (cy + h * 0.4) * SS], 0, 180, outline=col, width=int(width * SS))
        c.line([(cx - h * 0.7, cy - h * 0.45), (cx + h * 0.7, cy - h * 0.45)], col, width)
        c.line([(cx, cy + h * 0.4), (cx, cy + h * 0.8)], col, width)
        c.line([(cx - h * 0.45, cy + h * 0.85), (cx + h * 0.45, cy + h * 0.85)], col, width)
        c.arc(cx - h * 0.75, cy - h * 0.2, h * 0.3, 90, 270, col, width)
        c.arc(cx + h * 0.75, cy - h * 0.2, h * 0.3, 270, 90, col, width)
    elif name == 'help':
        c.circle(cx, cy, h * 0.9, outline=col, width=width)
        c.text(cx, cy, '?', 'jak_b', s * 0.6, col, 'mm')
    elif name == 'lock':
        c.rr(cx - h * 0.7, cy - h * 0.1, h * 1.4, h * 1.0, 2, outline=col, width=width)
        c.arc(cx, cy - h * 0.15, h * 0.45, 180, 360, col, width)
    elif name == 'runner':
        c.circle(cx + h * 0.25, cy - h * 0.75, h * 0.22, fill=col)
        c.line([(cx + h * 0.1, cy - h * 0.4), (cx - h * 0.1, cy + h * 0.15)], col, width * 1.2)
        c.line([(cx - h * 0.6, cy - h * 0.25), (cx - h * 0.1, cy - h * 0.35), (cx + h * 0.45, cy - h * 0.05)], col, width)
        c.line([(cx - h * 0.1, cy + h * 0.15), (cx + h * 0.45, cy + h * 0.45), (cx + h * 0.3, cy + h * 0.95)], col, width)
        c.line([(cx - h * 0.1, cy + h * 0.15), (cx - h * 0.45, cy + h * 0.6), (cx - h * 0.9, cy + h * 0.55)], col, width)
    elif name == 'drop':
        c.circle(cx, cy + h * 0.25, h * 0.55, outline=col, width=width)
        c.line([(cx - h * 0.5, cy + h * 0.05), (cx, cy - h * 0.9), (cx + h * 0.5, cy + h * 0.05)], col, width)
    elif name == 'check':
        c.circle(cx, cy, h * 0.9, outline=col, width=width)
        c.line([(cx - h * 0.4, cy), (cx - h * 0.1, cy + h * 0.3), (cx + h * 0.45, cy - h * 0.3)], col, width)
    elif name == 'star':
        pts = []
        for k in range(10):
            r = h if k % 2 == 0 else h * 0.45
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        c.poly(pts, outline=col, width=width)
    elif name == 'heart':
        c.arc(cx - h * 0.35, cy - h * 0.2, h * 0.38, 150, 360, col, width)
        c.arc(cx + h * 0.35, cy - h * 0.2, h * 0.38, 180, 30, col, width)
        c.line([(cx - h * 0.68, cy), (cx, cy + h * 0.7), (cx + h * 0.68, cy)], col, width)
    elif name == 'warning':
        c.poly([(cx, cy - h * 0.85), (cx + h * 0.9, cy + h * 0.75), (cx - h * 0.9, cy + h * 0.75)], outline=col, width=width)
        c.text(cx, cy + h * 0.15, '!', 'jak_b', s * 0.55, col, 'mm')
    elif name == 'plus':
        c.line([(cx - h * 0.6, cy), (cx + h * 0.6, cy)], col, width)
        c.line([(cx, cy - h * 0.6), (cx, cy + h * 0.6)], col, width)
    elif name == 'close':
        c.line([(cx - h * 0.5, cy - h * 0.5), (cx + h * 0.5, cy + h * 0.5)], col, width)
        c.line([(cx + h * 0.5, cy - h * 0.5), (cx - h * 0.5, cy + h * 0.5)], col, width)
    elif name == 'pause':
        c.rr(cx - h * 0.55, cy - h * 0.6, h * 0.35, h * 1.2, 1, outline=col, width=width)
        c.rr(cx + h * 0.2, cy - h * 0.6, h * 0.35, h * 1.2, 1, outline=col, width=width)
    elif name == 'repeat':
        c.arc(cx, cy, h * 0.65, 200, 340, col, width)
        c.arc(cx, cy, h * 0.65, 20, 160, col, width)
        c.line([(cx + h * 0.35, cy - h * 0.75), (cx + h * 0.65, cy - h * 0.22)], col, width)
        c.line([(cx - h * 0.35, cy + h * 0.75), (cx - h * 0.65, cy + h * 0.22)], col, width)
    elif name == 'pencil':
        c.line([(cx - h * 0.6, cy + h * 0.6), (cx + h * 0.5, cy - h * 0.5)], col, width * 1.4)
        c.line([(cx - h * 0.75, cy + h * 0.75), (cx - h * 0.6, cy + h * 0.6)], col, width)
    elif name == 'calendar':
        icon(c, 'menu', cx, cy, s, col, width)
    elif name == 'camera':
        c.rr(cx - h, cy - h * 0.55, s, h * 1.4, 3, outline=col, width=width)
        c.circle(cx, cy + h * 0.15, h * 0.38, outline=col, width=width)
        c.line([(cx - h * 0.35, cy - h * 0.55), (cx - h * 0.2, cy - h * 0.8), (cx + h * 0.2, cy - h * 0.8), (cx + h * 0.35, cy - h * 0.55)], col, width)
    elif name == 'gallery':
        c.rr(cx - h, cy - h * 0.75, s, h * 1.5, 3, outline=col, width=width)
        c.line([(cx - h * 0.8, cy + h * 0.55), (cx - h * 0.2, cy - h * 0.05), (cx + h * 0.2, cy + h * 0.3), (cx + h * 0.45, cy + h * 0.1), (cx + h * 0.8, cy + h * 0.45)], col, width)
        c.circle(cx + h * 0.4, cy - h * 0.35, h * 0.15, fill=col)
    elif name == 'send':
        c.poly([(cx - h * 0.85, cy - h * 0.75), (cx + h * 0.9, cy), (cx - h * 0.85, cy + h * 0.75), (cx - h * 0.45, cy)], outline=col, width=width)
        c.line([(cx - h * 0.45, cy), (cx + h * 0.2, cy)], col, width)


# ---------- Avatares ficticios (estilo de los avatares de la app) ----------

def avatar(c: Canvas, cx, cy, r, style):
    skins = {'hat': '#C88C61', 'band': '#F2C49B', 'boy': '#F2C49B'}
    rings = {'hat': '#F4A0B8', 'band': '#F4A0B8', 'boy': '#7CC3F0'}
    c.circle(cx, cy, r, fill='#FFF0F5' if style != 'boy' else '#E6F4FF', outline=rings[style], width=2)
    skin = skins[style]
    c.ellipse(cx - r * 0.75, cy + r * 0.45, r * 1.5, r * 0.9, fill=PINK if style != 'boy' else '#7CC3F0')
    c.circle(cx, cy - r * 0.02, r * 0.5, fill=skin)
    if style == 'hat':
        c.ellipse(cx - r * 0.85, cy - r * 0.55, r * 1.7, r * 0.35, fill='#8B5CF6')
        c.d.chord([(cx - r * 0.5) * SS, (cy - r * 0.95) * SS, (cx + r * 0.5) * SS, (cy - r * 0.15) * SS], 180, 360, fill='#8B5CF6')
        c.circle(cx - r * 0.55, cy + r * 0.05, r * 0.16, fill='#3A2A24')
        c.circle(cx + r * 0.55, cy + r * 0.05, r * 0.16, fill='#3A2A24')
    elif style == 'band':
        c.d.chord([(cx - r * 0.55) * SS, (cy - r * 0.62) * SS, (cx + r * 0.55) * SS, (cy + r * 0.3) * SS], 180, 360, fill='#3A2A24')
        c.rr(cx - r * 0.5, cy - r * 0.42, r, r * 0.13, 2, fill='#8B5CF6')
    else:
        c.d.chord([(cx - r * 0.52) * SS, (cy - r * 0.6) * SS, (cx + r * 0.52) * SS, (cy + r * 0.2) * SS], 180, 360, fill='#5A3A24')
    c.circle(cx - r * 0.18, cy, r * 0.06, fill='#1F2A44')
    c.circle(cx + r * 0.18, cy, r * 0.06, fill='#1F2A44')
    c.arc(cx, cy + r * 0.1, r * 0.17, 20, 160, '#9A3B3B', 1.5)


KIDS = [('Sofi', 'hat'), ('Mía', 'band'), ('Leo', 'boy')]


# ---------- Pantallas (estructura tomada de las capturas reales) ----------

def tutor_top(c: Canvas):
    c.image(LOGO, 14, 12, 36, 36)
    c.text(58, 31, 'Warrior Kids', 'jak_b', 15, TEXT, 'lm')
    c.rr(214, 9, 134, 44, 22, fill=CARD2)
    c.text(248, 31, 'Niñez', 'jak_b', 13, TEXT, 'mm')
    c.rr(282, 13, 62, 36, 18, fill=AMBER)
    icon(c, 'lock', 297, 31, 12, NAVY, 1.6)
    c.text(322, 31, 'Tutor', 'jak_b', 12, NAVY, 'mm')
    x = 14
    for i, (name, style) in enumerate(KIDS):
        selected = i == 0
        c.rr(x, 64, 104, 52, 26, fill='#3A2D08' if selected else CARD, outline=AMBER if selected else INACTIVE, width=2 if selected else 1)
        avatar(c, x + 28, 90, 20, style)
        c.text(x + 54, 90, name, 'jak_b', 12, TEXT, 'lm')
        x += 114


def bottom_bar(c: Canvas, items, active, accent_soft, text_col, muted_col, bg):
    c.rr(0, 712, SW, 80, 26, fill=bg)
    step = SW / len(items)
    for i, (label, name) in enumerate(items):
        cx = step * i + step / 2
        if label == active:
            c.rr(cx - 24, 722, 48, 30, 15, fill=accent_soft)
        icon(c, name, cx, 737, 18, text_col if label == active else muted_col, 1.7)
        c.text(cx, 765, label, 'jak_b' if label == active else 'jak_sb', 10, text_col if label == active else muted_col, 'mm')


TUTOR_TABS = [('Familia', 'home'), ('Recetas', 'recipes'), ('Menú', 'menu'), ('Gestión', 'shield'), ('Ajustes', 'gear')]
CHILD_TABS = [('Familia', 'home'), ('Recetas', 'recipes'), ('Logros', 'trophy'), ('Ajustes', 'gear'), ('Ayuda', 'help')]


def screen_register() -> Image.Image:
    c = Canvas(SW, SH, NAVY)
    c.image(LOGO, 22, 64, 48, 48)
    c.text(80, 80, 'Warrior Kids', 'jak_b', 20, TEXT, 'lm')
    c.text(80, 102, 'CRECEMOS EN FAMILIA', 'jak_b', 10, MUTED, 'lm')
    c.text(20, 140, '¡Qué gusto conocerte!', 'fredoka', 28, TEXT)
    c.text(20, 180, 'Crea una cuenta para guardar el espacio de tu familia.', 'jak', 12, MUTED)
    c.rr(18, 206, 324, 372, 24, fill='#FFFFFF')
    for label, y in (('Nombre', 226), ('Correo electrónico', 310), ('Contraseña', 394)):
        c.text(36, y, label, 'jak_b', 12, '#0F172A')
        c.rr(34, y + 20, 292, 44, 12, fill='#F8FAFC', outline='#E2E8F0', width=1)
    c.rr(34, 476, 292, 46, 23, fill=AMBER)
    c.text(180, 499, 'Crear cuenta', 'jak_sb', 15, '#0F172A', 'mm')
    c.text(180, 550, 'Ya tengo una cuenta', 'jak_b', 12, '#0EA5C6', 'mm')
    c.wrap(180, 604, 'Cada cuenta tutora tiene su propio espacio familiar. Los datos se guardan en la nube y no se comparten con otras cuentas.',
           'jak', 11, '#64748B', 290, 16, 'ma')
    return c.done()


REGISTER_FIELDS = [(48, 268, '¿Cómo te llamas?'), (48, 352, 'familia@ejemplo.com'), (48, 436, '')]


def screen_tutor_home() -> Image.Image:
    c = Canvas(SW, SH, NAVY)
    tutor_top(c)
    c.rr(14, 130, 332, 204, 24, fill=CARD)
    c.text(32, 152, '¡Hola, Mariana!', 'fredoka', 26, TEXT)
    c.wrap(32, 192, 'Acompaña los hábitos de tu familia. Puntos del perfil: Sofi.', 'jak', 13, MUTED, 190, 18)
    c.rr(32, 240, 100, 26, 13, fill='#2A2F3A')
    icon(c, 'star', 47, 253, 12, GOLD, 1.5)
    c.text(58, 253, '340 puntos', 'jak_b', 11, TEXT, 'lm')
    c.rr(32, 278, 196, 42, 21, fill=AMBER)
    c.text(130, 299, 'Control parental', 'jak_sb', 14, NAVY, 'mm')
    c.image(LOGO, 222, 196, 128, 128)
    for x, label, value in ((14, 'Perfiles infantiles', '3'), (186, 'Por revisar', '0')):
        c.rr(x, 346, 160, 78, 18, fill=CARD)
        c.text(x + 16, 362, label, 'jak', 12, MUTED)
        c.text(x + 16, 384, value, 'fredoka', 28, TEXT)
    c.rr(14, 436, 332, 266, 24, fill=CARD)
    c.text(32, 456, 'Por revisar', 'jak_b', 17, TEXT)
    c.text(32, 482, 'Aquí verás lo que necesite tu respuesta.', 'jak', 12, MUTED)
    c.rr(30, 512, 300, 120, 18, fill='#3A2D08', outline='#A77A16', width=1.5)
    icon(c, 'trophy', 180, 546, 26, AMBER, 2.2)
    c.text(180, 580, '¡Todo al día!', 'jak_b', 13, TEXT, 'mm')
    c.wrap(180, 596, 'No hay actividades pendientes. ¡Gracias por acompañar!', 'jak_sb', 11, TEXT, 250, 15, 'ma')
    bottom_bar(c, TUTOR_TABS, 'Familia', '#3A2D08', TEXT, MUTED, CARD)
    return c.done()


def pill(c: Canvas, x, y, label, active, accent, text_dark, text_light, bg, h=36, size=12, check=False):
    w = c.width_of(label, 'jak_b', size) + (40 if check else 28)
    c.rr(x, y, w, h, h / 2, fill=accent if active else bg, outline=None if active else INACTIVE, width=1)
    tx = x + 14
    if check:
        c.line([(x + 12, y + h / 2), (x + 16, y + h / 2 + 4), (x + 23, y + h / 2 - 4)], text_dark, 1.8)
        tx = x + 28
    c.text(tx, y + h / 2, label, 'jak_b', size, text_dark if active else text_light, 'lm')
    return x + w + 8


def screen_tutor_menu() -> Image.Image:
    c = Canvas(SW, SH, NAVY)
    tutor_top(c)
    c.text(16, 132, 'ORGANIZACIÓN FAMILIAR', 'jak_b', 10, AMBER)
    c.text(16, 148, 'Menú de la semana', 'fredoka', 27, TEXT)
    c.text(16, 186, 'Planeen tres momentos de comida para cada día.', 'jak', 12, MUTED)
    x = 16
    for day in ('Lunes', 'Martes', 'Miércoles'):
        x = pill(c, x, 212, day, False, AMBER, NAVY, TEXT, CARD)
    pill(c, x, 212, 'Jueves (hoy)', True, AMBER, NAVY, TEXT, CARD, check=True)
    c.text(16, 264, 'Menú del Jueves', 'jak_b', 14, TEXT)
    c.rr(14, 290, 332, 50, 14, fill='#3A1515', outline='#7F1D1D', width=1.5)
    icon(c, 'warning', 34, 315, 16, RED, 1.6)
    c.text(52, 315, 'Alergias registradas: Cacahuate.', 'jak_b', 12, TEXT, 'lm')
    c.rr(14, 350, 332, 62, 14, fill='#3A2D08', outline='#A77A16', width=1.5)
    icon(c, 'heart', 34, 381, 16, AMBER, 1.6)
    c.wrap(52, 362, 'Preferencias (no son alergias): le gusta Fruta y Avena. No le gusta Brócoli.', 'jak_b', 11, TEXT, 280, 15)
    c.wrap(16, 424, 'Las alertas son orientativas. Que no aparezca una alerta no significa que la receta sea segura: revisa ingredientes, etiquetas y posible contaminación cruzada.',
           'jak', 9.5, MUTED, 328, 13)
    c.rr(14, 476, 332, 124, 22, fill=CARD)
    c.text(32, 494, 'Desayuno', 'jak_b', 17, TEXT)
    icon(c, 'menu', 42, 548, 18, AMBER, 1.6)
    c.wrap(62, 534, 'Aún no hay receta. Agrega una o déjalo libre.', 'jak_sb', 12, TEXT, 100, 16)
    c.rr(186, 532, 144, 40, 20, fill='#123347', outline='#247C9C', width=1.5)
    icon(c, 'plus', 206, 552, 12, TEXT, 1.6)
    c.text(266, 552, 'Agregar receta', 'jak_b', 12, TEXT, 'mm')
    c.rr(14, 612, 332, 124, 22, fill=CARD)
    c.text(32, 630, 'Comida', 'jak_b', 17, TEXT)
    bottom_bar(c, TUTOR_TABS, 'Menú', '#3A2D08', TEXT, MUTED, CARD)
    return c.done()


def screen_tutor_manage() -> Image.Image:
    c = Canvas(SW, SH, NAVY)
    tutor_top(c)
    c.text(16, 134, 'Gestión de datos', 'jak_b', 16, TEXT)
    c.wrap(16, 158, 'Administra retos, actividades, recompensas y planes alimenticios para todos tus perfiles infantiles.', 'jak', 11.5, MUTED, 320, 16)
    x = pill(c, 16, 202, 'Retos', True, AMBER, NAVY, TEXT, CARD, h=40, size=13)
    pill(c, x, 202, 'Actividades', False, AMBER, NAVY, TEXT, CARD, h=40, size=13)
    x = pill(c, 16, 252, 'Recompensas', False, AMBER, NAVY, TEXT, CARD, h=40, size=13)
    pill(c, x, 252, 'Planes', False, AMBER, NAVY, TEXT, CARD, h=40, size=13)
    c.rr(14, 306, 332, 44, 22, fill=CYAN)
    icon(c, 'plus', 140, 328, 12, NAVY, 1.8)
    c.text(186, 328, 'Nuevo reto', 'jak_sb', 13, NAVY, 'mm')
    c.rr(14, 364, 332, 340, 24, fill=CARD)
    c.wrap(32, 382, 'Moverse en familia toda la semana', 'fredoka_sb', 20, TEXT, 290, 26)
    c.text(32, 440, '500 puntos · 22/11/2026 al 28/11/2026', 'jak', 12, MUTED)
    c.rr(32, 470, 84, 34, 10, fill=CARD2, outline=INACTIVE, width=1)
    icon(c, 'pencil', 50, 487, 12, TEXT, 1.4)
    c.text(84, 487, 'Editar', 'jak_sb', 11, TEXT, 'mm')
    c.rr(124, 470, 96, 34, 10, fill='#5A1D1D', outline='#7F1D1D', width=1)
    icon(c, 'close', 142, 487, 12, RED, 1.6)
    c.text(178, 487, 'Eliminar', 'jak_sb', 11, RED, 'mm')
    c.text(32, 522, 'Asignar a', 'jak_b', 13, TEXT)
    x = 32
    for label in ('Todos', 'Sofi', 'Mía', 'Leo'):
        x = pill(c, x, 548, label, False, AMBER, NAVY, TEXT, CARD, h=38, size=12)
    bottom_bar(c, TUTOR_TABS, 'Gestión', '#3A2D08', TEXT, MUTED, CARD)
    return c.done()


def sheet_picker() -> Image.Image:
    c = Canvas(SW, SH)
    c.rr(0, 418, SW, 400, 28, fill=CARD)
    c.rr(160, 428, 40, 5, 3, fill=INACTIVE)
    c.text(18, 448, '¿Quién va a usar la app?', 'fredoka', 21, TEXT)
    c.text(18, 480, 'Elige el perfil infantil para esta sesión.', 'jak', 12, MUTED)
    for i, (name, style) in enumerate(KIDS):
        y = 506 + i * 62
        c.rr(16, y, 328, 52, 16, fill=CARD2, outline=INACTIVE, width=1)
        avatar(c, 46, y + 26, 20, style)
        c.text(76, y + 26, name, 'jak_b', 13, TEXT, 'lm')
    c.rr(16, 700, 328, 46, 16, fill=NAVY, outline=INACTIVE, width=1)
    c.text(180, 723, 'Cancelar', 'jak_sb', 13, TEXT, 'mm')
    return c.done()


def child_top(c: Canvas):
    c.image(LOGO, 14, 12, 36, 36)
    c.text(58, 31, 'Warrior Kids', 'jak_b', 15, N_TEXT, 'lm')
    c.rr(214, 9, 134, 44, 22, fill=N_BG2, outline=PINK_L, width=1.5)
    c.rr(218, 13, 66, 36, 18, fill=PINK)
    c.text(251, 31, 'Niñez', 'jak_b', 12, N_BG, 'mm')
    icon(c, 'lock', 298, 31, 12, N_TEXT, 1.6)
    c.text(325, 31, 'Tutor', 'jak_b', 12, N_TEXT, 'mm')
    avatar(c, 38, 90, 22, 'hat')
    c.rr(70, 76, 64, 30, 15, fill=N_CARD)
    c.text(102, 91, 'Sofi', 'jak_b', 13, N_TEXT, 'mm')


def screen_child_home() -> Image.Image:
    c = Canvas(SW, SH, N_BG)
    child_top(c)
    c.rr(14, 124, 332, 172, 24, fill=N_CARD)
    c.text(32, 146, '¡Hola, Sofi!', 'fredoka', 26, N_TEXT)
    c.wrap(32, 184, 'jueves, 26 de noviembre Cada pequeño paso cuenta.', 'jak', 12.5, N_MUTED, 180, 17)
    c.rr(32, 224, 92, 24, 12, fill=N_PANEL)
    icon(c, 'star', 46, 236, 11, GOLD, 1.4)
    c.text(56, 236, '615 puntos', 'jak_b', 10.5, N_TEXT, 'lm')
    c.rr(32, 256, 192, 40, 20, fill=PINK)
    c.text(128, 276, 'Personalizar avatar', 'jak_sb', 13, N_BG, 'mm')
    c.image(LOGO, 222, 172, 124, 124)
    c.rr(14, 308, 332, 184, 24, fill=N_CARD, outline=PINK, width=2)
    c.circle(52, 346, 22, fill=N_PANEL)
    icon(c, 'runner', 52, 346, 24, PINK, 2)
    c.text(84, 334, 'Tu siguiente paso', 'jak_b', 10, N_TEXT)
    c.text(84, 350, 'Elige un movimiento', 'fredoka', 19, N_TEXT)
    c.wrap(30, 386, 'Hay actividades nuevas para hoy. Escoge la que te guste.', 'jak', 12.5, N_TEXT, 300, 18)
    c.rr(30, 432, 300, 44, 22, fill=PINK)
    c.text(180, 454, 'Ver actividades', 'jak_sb', 14, N_BG, 'mm')
    c.text(16, 506, '¡Vas muy bien! Ya llevas 2 de 3 pasos.', 'jak_sb', 12, N_TEXT)
    for i, (label, state, name, col) in enumerate((('Agua', 'Listo', 'check', GREEN), ('Plato', 'Listo', 'check', GREEN), ('Movimiento', 'Cuando quieras', 'runner', N_MUTED))):
        x = 14 + i * 113
        c.rr(x, 530, 106, 74, 16, fill='#123A33' if col == GREEN else N_CARD, outline=col if col == GREEN else N_PANEL, width=1.5)
        icon(c, name, x + 53, 550, 16, col if col == GREEN else N_TEXT, 1.6)
        c.text(x + 53, 572, label, 'jak_b', 11, N_TEXT, 'mm')
        c.text(x + 53, 590, state, 'jak', 10, N_MUTED, 'mm')
    c.rr(14, 616, 160, 110, 22, fill=N_CARD, outline=PINK_L, width=1.5)
    c.rr(186, 616, 160, 110, 22, fill=N_CARD, outline=LILAC, width=1.5)
    c.circle(94, 652, 20, fill=N_PANEL)
    icon(c, 'drop', 94, 652, 18, PINK_L, 1.7)
    c.circle(266, 652, 20, fill=N_PANEL)
    icon(c, 'trophy', 266, 654, 18, LILAC, 1.7)
    c.text(94, 688, 'Mis hábitos y retos', 'jak_b', 12, N_TEXT, 'mm')
    c.text(266, 688, 'Mis logros', 'jak_b', 12, N_TEXT, 'mm')
    bottom_bar(c, CHILD_TABS, 'Familia', N_PANEL, N_TEXT, N_MUTED, N_BG2)
    return c.done()


ACTIVITIES = [
    ('Sentadillas con peso corporal', '10 min · 6 a 12 años'),
    ('Flexiones en pared o de rodillas', '10 min · 6 a 12 años'),
    ('Plancha sobre rodillas', '5 a 10 min · 6 a 12 años'),
    ('Puente de glúteo', '5 a 10 min · 6 a 12 años'),
]


def screen_child_movement() -> Image.Image:
    c = Canvas(SW, SH, N_BG)
    child_top(c)
    c.rr(14, 124, 332, 42, 14, fill=N_CARD, outline=N_PANEL, width=1)
    icon(c, 'home', 128, 145, 15, N_TEXT, 1.6)
    c.text(190, 145, 'Volver al inicio', 'jak_sb', 13, N_TEXT, 'mm')
    c.text(16, 182, 'Movimiento', 'fredoka', 26, N_TEXT)
    c.rr(14, 224, 332, 340, 24, fill=N_CARD)
    c.text(32, 242, 'Movimiento de hoy', 'fredoka', 19, N_TEXT)
    c.wrap(32, 274, 'Tus actividades cambian cada día. Elige una segura y pide apoyo si lo necesitas.', 'jak', 12, N_MUTED, 296, 17)
    for i, (title, meta) in enumerate(ACTIVITIES):
        y = 326 + i * 58
        icon(c, 'runner', 42, y + 14, 22, PINK, 1.9)
        end = c.wrap(64, y, title, 'jak_b', 12, N_TEXT, 170, 16)
        c.text(64, end, meta, 'jak', 10.5, N_MUTED)
        c.text(330, y + 14, 'Ver actividad', 'jak_b', 10.5, PINK, 'rm')
    c.rr(14, 578, 332, 150, 24, fill=N_CARD)
    c.text(32, 596, 'Muévete con cuidado', 'fredoka', 19, N_TEXT)
    c.text(32, 628, 'Ideas sencillas para disfrutar en familia.', 'jak', 12, N_MUTED)
    bottom_bar(c, CHILD_TABS, 'Familia', N_PANEL, N_TEXT, N_MUTED, N_BG2)
    return c.done()


def screen_activity(running: bool) -> Image.Image:
    c = Canvas(SW, SH, N_BG)
    c.text(16, 34, 'Sentadillas con peso corporal', 'jak_b', 16, N_TEXT, 'lm')
    c.circle(330, 34, 18, fill=N_PANEL)
    icon(c, 'close', 330, 34, 14, N_TEXT, 1.8)
    icon(c, 'runner', 46, 104, 46, PINK, 3)
    c.text(180, 184, 'En curso. Ve a tu ritmo.' if running else 'Cuando quieras, toca Empezar.', 'jak', 12, N_MUTED, 'mm')
    if running:
        c.rr(14, 204, 160, 46, 16, fill=N_CARD, outline=N_PANEL, width=1.5)
        icon(c, 'pause', 66, 227, 14, N_TEXT, 1.5)
        c.text(108, 227, 'Pausar', 'jak_sb', 13, N_TEXT, 'mm')
        c.rr(186, 204, 160, 46, 16, fill=N_CARD, outline=N_PANEL, width=1.5)
        icon(c, 'repeat', 234, 227, 15, N_TEXT, 1.5)
        c.text(282, 227, 'Reiniciar', 'jak_sb', 13, N_TEXT, 'mm')
    else:
        c.rr(14, 204, 332, 46, 23, fill=PINK)
        icon(c, 'runner', 140, 227, 15, N_BG, 1.6)
        c.text(186, 227, 'Empezar', 'jak_sb', 14, N_BG, 'mm')
    c.rr(14, 262, 332, 46, 23, fill=N_BG2, outline=N_PANEL, width=1.5)
    c.text(180, 285, 'Terminé · Registrar' if running else 'Ya la hice · Registrar', 'jak_b', 13, N_TEXT, 'mm')
    c.rr(14, 322, 120, 28, 14, fill=N_BG2, outline=N_PANEL, width=1)
    c.text(74, 336, '10 min por sesión', 'jak_b', 10.5, N_TEXT, 'mm')
    c.rr(142, 322, 96, 28, 14, fill=N_BG2, outline=N_PANEL, width=1)
    icon(c, 'star', 158, 336, 11, GOLD, 1.4)
    c.text(198, 336, '15 puntos', 'jak_b', 10.5, N_TEXT, 'mm')
    c.rr(14, 364, 332, 270, 22, fill=N_CARD)
    c.text(32, 382, 'Recomendación de la actividad', 'fredoka', 17, N_TEXT)
    lines = ['Edad: 6 a 12 años', 'Tipo: ejercicio peso corporal', 'Capacidades: fuerza de piernas', 'Intensidad: baja',
             'Frecuencia: 3 (no consecutivos)', 'Supervisión: adulto cerca', 'Material: ninguno', 'Espacio: superficie plana']
    for i, line in enumerate(lines):
        c.text(32, 414 + i * 26, line, 'jak', 12, N_TEXT)
    c.rr(14, 648, 332, 110, 22, fill=N_CARD)
    c.text(32, 666, 'Así se hace', 'fredoka', 17, N_TEXT)
    c.text(32, 698, '1. 3 series de 8 a 10 repeticiones.', 'jak', 12, N_TEXT)
    return c.done()


def screen_activity_form(base: Image.Image, marked: str) -> Image.Image:
    """Hoja «Registrar actividad» que aparece al tocar «Terminé · Registrar» (captura 16)."""
    c = Canvas(SW, SH)
    c.rr(0, 0, SW, SH, 0, fill=(10, 5, 18, 170))
    c.rr(0, 196, SW, 620, 28, fill=N_BG2)
    icon(c, 'runner', 30, 226, 20, PINK, 2)
    c.text(52, 226, 'Registrar actividad', 'jak_b', 16, N_TEXT, 'lm')
    c.circle(328, 226, 18, fill=N_PANEL)
    icon(c, 'close', 328, 226, 13, N_TEXT, 1.8)
    c.text(16, 262, 'Sentadillas con peso corporal', 'jak_sb', 12, N_TEXT)
    c.text(16, 288, 'Tiempo sugerido por la guía: 10 minutos.', 'jak', 12, N_TEXT)
    c.wrap(16, 312, f'Tu cronómetro marcó {marked}. Puedes corregir los minutos si hace falta.', 'jak', 12, N_TEXT, 326, 17)
    c.text(16, 356, '¿Cuántos minutos? (1 a 180)', 'jak_b', 12.5, N_TEXT)
    c.rr(14, 378, 332, 44, 12, fill=N_CARD, outline=N_PANEL, width=1.5)
    c.text(30, 400, '1', 'jak', 14, N_TEXT, 'lm')
    c.text(16, 438, 'Foto (opcional)', 'jak_b', 15, N_TEXT)
    c.wrap(16, 462, 'Puedes enviar sin foto. Si agregas una, se guarda en la nube de tu cuenta familiar y solo la ve tu persona tutora. Se borra si te pide repetir la actividad.',
           'jak', 11, N_MUTED, 328, 15)
    for x, name, label in ((14, 'camera', 'Tomar foto'), (186, 'gallery', 'Elegir foto')):
        c.rr(x, 526, 160, 42, 14, fill=N_CARD, outline=N_PANEL, width=1.5)
        icon(c, name, x + 40, 547, 14, N_TEXT, 1.5)
        c.text(x + 92, 547, label, 'jak_sb', 12, N_TEXT, 'mm')
    c.rr(14, 582, 332, 46, 23, fill=PINK)
    icon(c, 'send', 132, 605, 15, N_BG, 1.6)
    c.text(190, 605, 'Enviar sin foto', 'jak_sb', 14, N_BG, 'mm')
    c.rr(14, 640, 332, 46, 23, fill=N_BG, outline=N_PANEL, width=1.5)
    c.text(180, 663, 'Volver a la actividad', 'jak_sb', 13, N_TEXT, 'mm')
    out = base.copy()
    out.alpha_composite(c.done())
    return out


# ---------- Personajes flat ----------

def adult(arm_angle: float) -> Image.Image:
    c = Canvas(200, 330)
    skin, hair, shirt, pants = '#E0A77A', '#3A2A24', AMBER, INK
    c.rr(74, 206, 24, 110, 12, fill=pants)
    c.rr(102, 206, 24, 110, 12, fill=pants)
    c.ellipse(64, 308, 38, 16, fill='#111827')
    c.ellipse(98, 308, 38, 16, fill='#111827')
    c.rr(62, 118, 76, 104, 30, fill=shirt)
    c.line([(68, 136), (50, 206)], shirt, 20)
    c.circle(48, 212, 11, fill=skin)
    sx, sy = 132, 136
    ex, ey = sx + 72 * math.cos(math.radians(arm_angle)), sy + 72 * math.sin(math.radians(arm_angle))
    c.line([(sx, sy), (ex, ey)], shirt, 20)
    c.circle(ex, ey, 12, fill=skin)
    c.rr(90, 104, 20, 20, 6, fill=skin)
    c.circle(100, 80, 34, fill=skin)
    c.d.chord([66 * SS, 44 * SS, 134 * SS, 104 * SS], 180, 360, fill=hair)
    c.circle(100, 40, 16, fill=hair)
    c.circle(88, 82, 3.5, fill=INK)
    c.circle(112, 82, 3.5, fill=INK)
    c.arc(100, 90, 10, 25, 155, '#9A3B3B', 3)
    c.circle(80, 94, 5, fill='#F4A0B8')
    c.circle(120, 94, 5, fill='#F4A0B8')
    return c.done()


def child(squat: float, arm_angle: float | None) -> Image.Image:
    c = Canvas(160, 260)
    skin, hair, shirt, pants = '#C88C61', '#3A2A24', PINK, '#5B4B8A'
    drop = 34 * squat
    hip_y = 172 + drop
    for side in (-1, 1):
        hx = 80 + side * 11
        kx, ky = 80 + side * (14 + 24 * squat), 208 + 8 * squat
        fx, fy = 80 + side * 13, 246
        c.line([(hx, hip_y), (kx, ky), (fx, fy)], pants, 16)
        c.ellipse(fx - 14 + side * 4, 240, 28, 12, fill='#111827')
    body_y = 104 + drop
    c.rr(54, body_y, 52, 74, 22, fill=shirt)
    if squat > 0.05:
        for side in (-1, 1):
            sx = 80 + side * 22
            c.line([(sx, body_y + 14), (80 + side * 52, body_y + 18 - 6 * squat)], shirt, 14)
            c.circle(80 + side * 54, body_y + 18 - 6 * squat, 8, fill=skin)
    else:
        c.line([(58, body_y + 14), (44, body_y + 64)], shirt, 14)
        c.circle(43, body_y + 70, 8, fill=skin)
        angle = 70 if arm_angle is None else arm_angle
        ex, ey = 102 + 50 * math.cos(math.radians(angle)), body_y + 14 + 50 * math.sin(math.radians(angle))
        c.line([(102, body_y + 14), (ex, ey)], shirt, 14)
        c.circle(ex, ey, 8, fill=skin)
    head_y = 66 + drop
    c.circle(80, head_y, 32, fill=skin)
    c.d.chord([46 * SS, (head_y - 36) * SS, 114 * SS, (head_y + 18) * SS], 180, 360, fill=hair)
    c.rr(48, head_y - 20, 64, 9, 4, fill=CYAN)
    c.circle(70, head_y + 4, 3, fill=INK)
    c.circle(90, head_y + 4, 3, fill=INK)
    c.arc(80, head_y + 12, 8, 25, 155, '#7A2B2B', 2.5)
    c.circle(62, head_y + 14, 4.5, fill='#F4A0B8')
    c.circle(98, head_y + 14, 4.5, fill='#F4A0B8')
    return c.done()


