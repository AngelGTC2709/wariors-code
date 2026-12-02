"""Historia animada de Warrior Kids: 30 s, vertical 9:16, con voz, música y subtítulos.

Las pantallas del teléfono son las de pantallas.py (redibujadas de las capturas reales de
promo/capturas/ con datos ficticios). La voz se genera con la voz de Windows en español
(México) y la música se sintetiza aquí; no se usa ningún servicio externo.

Uso:
    python promo/generar_historia.py            # video, portada y subtítulos en promo/historia/
    python promo/generar_historia.py --fotos D  # solo fotogramas clave y portada en la carpeta D
"""
from __future__ import annotations

import json
import math
import random
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path

import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

import pantallas as P

ROOT = P.ROOT
OUT_DIR = ROOT / 'promo' / 'historia'
W, H, FPS, DURATION = 1080, 1920, 30, 30.0
BILINEAR, LANCZOS = Image.Resampling.BILINEAR, Image.Resampling.LANCZOS
INK = P.INK

# ---------- Utilidades de animación ----------

def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, a, b):
    return clamp((t - a) / (b - a))


def ease(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_io(p):
    p = clamp(p)
    return 3 * p * p - 2 * p * p * p


def ease_back(p):
    p = clamp(p)
    return 1 + 2.70158 * (p - 1) ** 3 + 1.70158 * (p - 1) ** 2


def lerp(a, b, p):
    return a + (b - a) * p


def with_alpha(img, alpha):
    if alpha >= 0.999:
        return img
    out = img.copy()
    out.putalpha(out.getchannel('A').point(lambda v: int(v * clamp(alpha))))
    return out


def put(frame, sprite, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    """Pega un sprite centrado; admite escala, transparencia y giro."""
    if scale <= 0.01 or alpha <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        sprite = sprite.resize((max(1, round(sprite.width * scale)), max(1, round(sprite.height * scale))), BILINEAR)
    if abs(rot) > 0.1:
        sprite = sprite.rotate(rot, resample=BILINEAR, expand=True)
    sprite = with_alpha(sprite, alpha)
    frame.paste(sprite, (round(cx - sprite.width / 2), round(cy - sprite.height / 2)), sprite)


def chord(c, x, y, w, h, start, end, fill):
    s = P.SS
    c.d.chord([x * s, y * s, (x + w) * s, (y + h) * s], start, end, fill=fill)


def star_points(cx, cy, r_out, r_in, n=5, rot=-90):
    pts = []
    for k in range(n * 2):
        r = r_out if k % 2 == 0 else r_in
        a = math.radians(rot + k * 180 / n)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


# ---------- Pantallas reales (a 3x para poder acercar la cámara) ----------

print('Dibujando pantallas…')
SC = 3
P.set_scale(SC)
SCR = {
    'register': P.screen_register(),
    'tutor': P.screen_tutor_home(),
    'sheet': P.sheet_picker(),
    'child': P.screen_child_home(),
    'move': P.screen_child_movement(),
    'act': P.screen_activity(False),
    'act_run': P.screen_activity(True),
}
SCR['form'] = P.screen_activity_form(SCR['move'], '00:05')
SW, SH, BEZEL = P.SW, P.SH, 12
_phone = P.Canvas(SW + BEZEL * 2 + 18, SH + BEZEL * 2 + 18)
_phone.rr(18, 18, SW + BEZEL * 2, SH + BEZEL * 2, 52, fill=(31, 42, 68, 70))
_phone.rr(0, 0, SW + BEZEL * 2, SH + BEZEL * 2, 52, fill=INK)
_phone.rr(SW / 2 + BEZEL - 50, BEZEL - 6, 100, 26, 13, fill='#111827')
PHONE_HI = _phone.done()
_mask = P.Canvas(SW, SH)
_mask.rr(0, 0, SW, SH, 40, fill='#FFFFFF')
MASK_HI = _mask.done().getchannel('A')
P.set_scale(1)


def screen_text(img, x, y, txt, kind, size, fill, anchor='lm'):
    ImageDraw.Draw(img).text((x * SC, y * SC), txt, font=P.font(kind, int(size * SC)), fill=fill, anchor=anchor)


def register_state(t):
    img = SCR['register'].copy()
    values = [('Mariana', 5.8, 6.5), ('familia@ejemplo.com', 6.6, 7.6), ('••••••••', 7.7, 8.05)]
    for (x, y, placeholder), (value, a, b) in zip(P.REGISTER_FIELDS, values):
        typed = value[:int(len(value) * prog(t, a, b))]
        if typed:
            screen_text(img, x, y, typed, 'jak', 14, '#0F172A')
        elif placeholder:
            screen_text(img, x, y, placeholder, 'jak', 14, '#94A3B8')
        if a - 0.15 <= t <= b + 0.25 and int(t * 4) % 2 == 0:
            cx = x + P.font('jak', 14).getlength(typed) + 2
            ImageDraw.Draw(img).line([(cx * SC, (y - 9) * SC), (cx * SC, (y + 9) * SC)], fill=P.AMBER, width=2 * SC)
    return img


def picker_state(t):
    img = SCR['tutor'].copy()
    p = ease(prog(t, 11.3, 11.7))
    img.alpha_composite(Image.new('RGBA', img.size, (5, 10, 20, int(150 * p))))
    img.alpha_composite(SCR['sheet'], (0, int((1 - p) * 380 * SC)))
    if t >= 12.15:
        ImageDraw.Draw(img).rounded_rectangle([16 * SC, 506 * SC, 344 * SC, 558 * SC], radius=16 * SC, outline=P.AMBER, width=3 * SC)
    return img


def activity_state(t):
    img = (SCR['act_run'] if t >= 16.95 else SCR['act']).copy()
    secs = min(5, max(0, int(t - 16.95))) if t >= 16.95 else 0
    screen_text(img, 180, 160, f'00:{secs:02d}', 'jak_b', 14, P.N_TEXT, 'mm')
    return img


def slide(a, b, p, direction=1):
    p = ease(p)
    out = Image.new('RGBA', a.size)
    out.alpha_composite(a, (int(-direction * p * a.width), 0))
    out.alpha_composite(b, (int(direction * (1 - p) * a.width), 0))
    return out


def slide_up(a, b, p):
    out = a.copy()
    out.alpha_composite(b, (0, int((1 - ease(p)) * a.height)))
    return out


def screen_at(t):
    if t < 8.6:
        return register_state(t)
    if t < 9.0:
        return slide(register_state(8.6), SCR['tutor'], prog(t, 8.6, 9.0))
    if t < 11.3:
        return SCR['tutor']
    if t < 12.45:
        return picker_state(t)
    if t < 12.95:
        return Image.blend(picker_state(12.45), SCR['child'], ease(prog(t, 12.45, 12.95)))
    if t < 14.5:
        return SCR['child']
    if t < 14.9:
        return slide(SCR['child'], SCR['move'], prog(t, 14.5, 14.9))
    if t < 15.75:
        return SCR['move']
    if t < 16.15:
        return slide_up(SCR['move'], activity_state(16.15), prog(t, 15.75, 16.15))
    if t < 22.05:
        return activity_state(t)
    if t < 22.4:
        return Image.blend(activity_state(22.05), SCR['form'], ease(prog(t, 22.05, 22.4)))
    return SCR['form']


# Cámara del teléfono: (segundo, escala, centro x, centro y, giro). Escala 1 = 1 px por unidad.
def focus(k, fx, fy, x, y):
    """Centro del teléfono para que el punto (fx, fy) de la pantalla quede en (x, y)."""
    return (k, x - (fx - SW / 2) * k, y - (fy - SH / 2) * k)


HAND = (822, 1268)
CAM = [
    (4.6, 0.2, *HAND, -18),
    (5.45, 1.42, 540, 1000, 0),
    (5.9, 1.42, 540, 1000, 0),
    (6.6, *focus(1.75, 180, 360, 540, 1000), 0),
    (8.2, *focus(1.75, 180, 360, 540, 1000), 0),
    (8.7, 1.42, 540, 1000, 0),
    (10.15, 1.42, 540, 1000, 0),
    (10.75, *focus(2.6, 270, 40, 560, 820), 0),
    (11.05, *focus(2.6, 270, 40, 560, 820), 0),
    (11.45, 1.42, 540, 1000, 0),
    (16.2, 1.42, 540, 1000, 0),
    (16.65, *focus(2.15, 180, 210, 540, 1020), 0),
    (17.15, *focus(2.15, 180, 210, 540, 1020), 0),
    (17.8, 0.72, 880, 800, 4),
    (19.0, 0.72, 880, 800, 4),
    (19.45, *focus(2.5, 180, 175, 540, 980), 0),
    (20.35, *focus(2.5, 180, 175, 540, 980), 0),
    (20.85, 0.72, 880, 800, 4),
    (21.45, 0.72, 880, 800, 4),
    (21.85, 1.42, 540, 1000, 0),
    (22.95, 1.42, 540, 1000, 0),
    (23.55, 0.3, 920, 560, 14),
]


def camera(t):
    if t <= CAM[0][0]:
        return CAM[0][1:]
    for a, b in zip(CAM, CAM[1:]):
        if a[0] <= t <= b[0]:
            p = ease_io(prog(t, a[0], b[0]))
            return tuple(lerp(x, y, p) for x, y in zip(a[1:], b[1:]))
    return CAM[-1][1:]


def phone_point(cam, fx, fy):
    k, cx, cy, _ = cam
    return cx + (fx - SW / 2) * k, cy + (fy - SH / 2) * k


def draw_phone(frame, screen, cam, alpha=1.0):
    k, cx, cy, rot = cam
    fw, fh = round((SW + BEZEL * 2 + 18) * k), round((SH + BEZEL * 2 + 18) * k)
    sw, sh = round(SW * k), round(SH * k)
    phone = PHONE_HI.resize((fw, fh), BILINEAR)
    scr = screen.resize((sw, sh), BILINEAR)
    phone.paste(scr, (round(BEZEL * k), round(BEZEL * k)), MASK_HI.resize((sw, sh), BILINEAR))
    pw = (SW + BEZEL * 2) * k
    ph = (SH + BEZEL * 2) * k
    x0, y0 = cx - pw / 2, cy - ph / 2
    if abs(rot) > 0.1 or alpha < 0.999:
        put(frame, phone, x0 + fw / 2, y0 + fh / 2, 1, alpha, rot)
    else:
        frame.paste(phone, (round(x0), round(y0)), phone)


# ---------- Escenarios ----------

print('Dibujando escenarios y personajes…')


def build_room():
    c = P.Canvas(W, H, '#FFE6C2')
    c.rr(0, 1440, W, 480, 0, fill='#F2C38B')
    c.rr(0, 1428, W, 24, 0, fill='#E8A96A')
    c.rr(90, 300, 380, 470, 26, fill='#FFFFFF')
    c.rr(110, 320, 340, 430, 18, fill='#BDEBF5')
    c.ellipse(150, 420, 150, 60, fill='#FFFFFF')
    c.ellipse(240, 400, 130, 70, fill='#FFFFFF')
    c.circle(380, 380, 38, fill='#FFD45C')
    c.rr(274, 320, 12, 430, 0, fill='#FFFFFF')
    c.rr(110, 528, 340, 12, 0, fill='#FFFFFF')
    c.rr(640, 520, 340, 22, 11, fill='#C98A55')
    for i, (w_, col) in enumerate(((46, '#F472B6'), (38, '#30C8F2'), (52, '#A78BFA'), (40, '#10B981'), (44, '#F5A313'))):
        x = 660 + sum(b for b, _ in ((46, 0), (38, 0), (52, 0), (40, 0), (44, 0))[:i]) + i * 8
        c.rr(x, 520 - (110 + (i % 2) * 24), w_, 110 + (i % 2) * 24, 6, fill=col)
    c.rr(880, 1250, 110, 150, 22, fill='#E07A5F')
    for dx, dy, r in ((-40, -60, 44), (30, -90, 50), (0, -150, 46), (55, -30, 36), (-55, -120, 34)):
        c.circle(935 + dx, 1250 + dy, r, fill='#4CAF7A')
    c.ellipse(90, 1600, 900, 210, fill='#F7A8C4')
    c.ellipse(150, 1625, 780, 160, fill='#F9BDD4')
    return c.done()


def build_vivid():
    c = P.Canvas(W, H, '#FFD9EC')
    cols = ['#FFC8E2', '#FFE3A3']
    for k in range(18):
        a0, a1 = k * 20, k * 20 + 10
        pts = [(540, 900)] + [(540 + math.cos(math.radians(a)) * 2200, 900 + math.sin(math.radians(a)) * 2200) for a in (a0, a1)]
        c.poly(pts, fill=cols[k % 2])
    for x, y, r, col in ((120, 380, 160, '#BDEBF5'), (980, 640, 140, '#E2D9FF'), (90, 1250, 130, '#C8F0D8'), (1010, 1300, 150, '#BDEBF5')):
        c.circle(x, y, r, fill=col)
    c.rr(0, 1500, W, 420, 0, fill='#FFE3A3')
    c.rr(0, 1488, W, 24, 0, fill='#F5C46A')
    return c.done()


ROOM = build_room()
VIVID = build_vivid()


# ---------- Personajes expresivos ----------

def face(c, cx, cy, r, expr, look=0.0):
    ex, ey = r * 0.36, cy + r * 0.02
    lx = look * r * 0.09
    blush = '#F4A0B8' if expr in ('happy', 'joy') else '#F6C1C9'
    for s in (-1, 1):
        c.ellipse(cx + s * r * 0.55 - r * 0.15, cy + r * 0.28, r * 0.3, r * 0.17, fill=blush)
    if expr == 'joy':
        for s in (-1, 1):
            c.arc(cx + s * ex, ey + r * 0.05, r * 0.13, 200, 340, INK, r * 0.07)
    else:
        for s in (-1, 1):
            c.ellipse(cx + s * ex - r * 0.09 + lx, ey - r * 0.14, r * 0.18, r * 0.26, fill=INK)
            c.circle(cx + s * ex + lx + r * 0.035, ey - r * 0.06, r * 0.045, fill='#FFFFFF')
    if expr == 'unsure':
        for s in (-1, 1):
            c.line([(cx + s * ex * 0.6, ey - r * 0.36), (cx + s * ex * 1.35, ey - r * 0.27)], INK, r * 0.05)
    elif expr in ('happy', 'joy'):
        for s in (-1, 1):
            c.arc(cx + s * ex, ey - r * 0.22, r * 0.14, 210, 330, INK, r * 0.045)
    else:
        for s in (-1, 1):
            c.line([(cx + s * ex * 0.65, ey - r * 0.3), (cx + s * ex * 1.3, ey - r * 0.32)], INK, r * 0.045)
    my = cy + r * 0.42
    if expr == 'unsure':
        c.line([(cx - r * 0.15, my), (cx - r * 0.05, my - r * 0.03), (cx + r * 0.05, my + r * 0.01), (cx + r * 0.15, my - r * 0.02)], '#7A2B2B', r * 0.045)
    elif expr == 'neutral':
        c.arc(cx, my - r * 0.1, r * 0.16, 30, 150, '#7A2B2B', r * 0.05)
    else:
        mw = r * (0.42 if expr == 'happy' else 0.56)
        chord(c, cx - mw / 2, my - mw * 0.42, mw, mw * 0.85, 0, 180, '#7A2B2B')
        chord(c, cx - mw * 0.25, my + mw * 0.02, mw * 0.5, mw * 0.36, 0, 180, '#F28DA6')


def limb(c, a, b, end, sleeve, skin, w):
    """Brazo o pierna en dos tramos con codo/rodilla; la mitad final va en color piel."""
    c.line([a, b], sleeve, w)
    c.line([b, end], skin if skin else sleeve, w * 0.92)


KID_SKIN, KID_HAIR = '#C88C61', '#2E1F1A'


@lru_cache(maxsize=256)
def kid(expr, arms, squat_q=0, look_q=0, phase_q=0):
    squat, look, phase = squat_q / 20, look_q / 10, phase_q / 12 * 2 * math.pi
    c = P.Canvas(340, 580)
    cx, drop = 170, 70 * squat
    hip_y = 372 + drop
    for s in (-1, 1):
        knee = (cx + s * (28 + 52 * squat), 452 + 14 * squat)
        foot = (cx + s * 30, 540)
        c.line([(cx + s * 24, hip_y), knee, foot], '#5B4B8A', 36)
        c.ellipse(foot[0] - 34 + s * 8, 528, 68, 30, fill='#1F2A44')
        c.ellipse(foot[0] - 20 + s * 8, 534, 30, 10, fill='#FFFFFF')
    ty = 236 + drop
    c.rr(cx - 66, ty, 132, 156, 50, fill=P.PINK)
    c.poly(star_points(cx, ty + 74, 30, 13), fill=P.GOLD)
    sl, sr = (cx - 56, ty + 32), (cx + 56, ty + 32)
    if arms == 'up':
        targets = [((cx - 92, ty - 20), (cx - 104, ty - 120)), ((cx + 92, ty - 20), (cx + 104, ty - 120))]
    elif arms == 'forward':
        targets = [((cx - 104, ty + 46), (cx - 150, ty + 40)), ((cx + 104, ty + 46), (cx + 150, ty + 40))]
    elif arms == 'head':
        targets = [((cx - 84, ty + 92), (cx - 82, ty + 150)), ((cx + 112, ty + 4), (cx + 74, ty - 86))]
    elif arms == 'five':
        targets = [((cx - 84, ty + 92), (cx - 82, ty + 150)), ((cx + 104, ty - 14), (cx + 134, ty - 112))]
    elif arms == 'wave':
        wx = cx + 132 + 18 * math.sin(phase)
        targets = [((cx - 84, ty + 92), (cx - 82, ty + 150)), ((cx + 104, ty - 4), (wx, ty - 100))]
    else:
        targets = [((cx - 84, ty + 92), (cx - 82, ty + 150)), ((cx + 84, ty + 92), (cx + 82, ty + 150))]
    for shoulder, (elbow, hand) in zip((sl, sr), targets):
        limb(c, shoulder, elbow, hand, P.PINK, KID_SKIN, 30)
        c.circle(*hand, 18, fill=KID_SKIN)
    hy = 140 + drop
    c.circle(cx - 88, hy - 34, 42, fill=KID_HAIR)
    c.circle(cx + 88, hy - 34, 42, fill=KID_HAIR)
    c.rr(cx - 20, hy + 70, 40, 40, 12, fill=KID_SKIN)
    c.circle(cx, hy, 94, fill=KID_SKIN)
    chord(c, cx - 98, hy - 104, 196, 150, 180, 360, KID_HAIR)
    c.rr(cx - 92, hy - 70, 184, 22, 11, fill=P.CYAN)
    face(c, cx, hy + 14, 94, expr, look)
    return c.done()


AD_SKIN, AD_HAIR, AD_TOP = '#E0A77A', '#3A2A24', '#F5A313'


@lru_cache(maxsize=256)
def tutor(expr, arms, phase_q=0, look_q=0):
    phase, look = phase_q / 12 * 2 * math.pi, look_q / 10
    c = P.Canvas(400, 820)
    cx = 200
    for s in (-1, 1):
        c.rr(cx + s * 34 - 24, 470, 48, 310, 24, fill=INK)
        c.ellipse(cx + s * 34 - 38 + s * 10, 770, 76, 34, fill='#111827')
    c.rr(cx - 96, 250, 192, 250, 74, fill=AD_TOP)
    c.rr(cx - 40, 258, 80, 232, 32, fill='#FFFFFF')
    for y in (320, 370, 420):
        c.circle(cx - 52, y, 6, fill='#C27A08')
    sl, sr = (cx - 86, 290), (cx + 86, 290)
    if arms == 'phone':
        targets = [((cx - 132, 392), (cx - 112, 488)), ((cx + 122, 392), (cx + 60, 360))]
    elif arms == 'up':
        targets = [((cx - 140, 210), (cx - 150, 96)), ((cx + 140, 210), (cx + 150, 96))]
    elif arms == 'clap':
        gap = 26 + 22 * (0.5 + 0.5 * math.sin(phase))
        targets = [((cx - 128, 382), (cx - gap, 300)), ((cx + 128, 382), (cx + gap, 300))]
    elif arms == 'five':
        targets = [((cx - 140, 214), (cx - 176, 116)), ((cx + 112, 400), (cx + 108, 500))]
    else:
        targets = [((cx - 116, 392), (cx - 112, 500)), ((cx + 116, 392), (cx + 112, 500))]
    for shoulder, (elbow, hand) in zip((sl, sr), targets):
        limb(c, shoulder, elbow, hand, AD_TOP, AD_SKIN, 40)
        c.circle(*hand, 22, fill=AD_SKIN)
    if arms == 'phone':
        c.rr(cx + 34, 312, 50, 92, 10, fill=INK)
        c.rr(cx + 40, 320, 38, 72, 6, fill='#30C8F2')
        c.circle(cx + 60, 360, 22, fill=AD_SKIN)
    hy = 150
    c.rr(cx - 112, hy - 44, 74, 170, 37, fill=AD_HAIR)
    c.rr(cx + 38, hy - 44, 74, 170, 37, fill=AD_HAIR)
    c.rr(cx - 26, hy + 64, 52, 56, 16, fill=AD_SKIN)
    c.circle(cx, hy, 90, fill=AD_SKIN)
    chord(c, cx - 98, hy - 104, 196, 140, 180, 360, AD_HAIR)
    chord(c, cx - 30, hy - 100, 150, 96, 180, 360, AD_HAIR)
    face(c, cx, hy + 14, 90, expr, look)
    return c.done()


SHADOW = P.Canvas(300, 50)
SHADOW.ellipse(0, 0, 300, 50, fill=(90, 50, 20, 60))
SHADOW = SHADOW.done()


def place(frame, sprite, x, ground, lift=0.0, scale=1.0):
    put(frame, SHADOW, x, ground, scale * (1 - min(0.5, lift / 400)), 1)
    s = sprite if scale == 1 else sprite.resize((round(sprite.width * scale), round(sprite.height * scale)), BILINEAR)
    frame.paste(s, (round(x - s.width / 2), round(ground - s.height + 12 * scale - lift)), s)


# ---------- Partículas y gráficos ----------

def sparkle(size, col):
    c = P.Canvas(size, size)
    r = size / 2
    c.poly(star_points(r, r, r, r * 0.28, 4, -90), fill=col)
    return c.done()


SPARK_COLS = [P.GOLD, P.PINK, P.CYAN, '#FFFFFF', P.LILAC, '#34D399']
SPARKS = [sparkle(64, col) for col in SPARK_COLS]
CONFETTI = []
for col in SPARK_COLS:
    cc = P.Canvas(40, 22)
    cc.rr(0, 0, 40, 22, 6, fill=col)
    CONFETTI.append(cc.done())
_ring = P.Canvas(600, 600)
_ring.circle(300, 300, 290, outline='#FFFFFF', width=16)
RING = _ring.done()
_heart = P.Canvas(80, 72)
_heart.circle(22, 24, 22, fill=P.PINK)
_heart.circle(58, 24, 22, fill=P.PINK)
_heart.poly([(2, 32), (78, 32), (40, 72)], fill=P.PINK)
HEART = _heart.done()


def bubble_q():
    c = P.Canvas(110, 120)
    c.circle(55, 55, 50, fill='#FFFFFF')
    c.poly([(30, 92), (52, 104), (20, 118)], fill='#FFFFFF')
    c.text(55, 56, '?', 'fredoka', 62, '#8A97A8', 'mm')
    return c.done()


QUESTION = bubble_q()


def activity_card():
    """Tarjeta flotante del gancho: nombre y datos reales de la actividad, sin interfaz inventada."""
    c = P.Canvas(440, 250)
    c.rr(10, 14, 420, 226, 36, fill=(31, 42, 68, 40))
    c.rr(0, 0, 420, 226, 36, fill='#FFFFFF')
    c.circle(78, 82, 50, fill='#FCE7F3')
    P.icon(c, 'runner', 78, 82, 58, P.PINK, 5)
    c.wrap(146, 44, 'Sentadillas con peso corporal', 'fredoka_sb', 30, INK, 250, 36)
    c.text(146, 132, '10 min · 6 a 12 años', 'jak_sb', 22, '#64748B')
    c.rr(40, 172, 340, 18, 9, fill='#F1F5F9')
    return c.done()


CARD = activity_card()


class Burst:
    def __init__(self, t0, x, y, n, speed, life, gravity=0.0, confetti=False, seed=1):
        rng = random.Random(seed)
        self.t0, self.x, self.y, self.life, self.g = t0, x, y, life, gravity
        self.parts = []
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            v = speed * rng.uniform(0.45, 1.0)
            sprite = rng.choice(CONFETTI if confetti else SPARKS)
            self.parts.append((math.cos(a) * v, math.sin(a) * v - (speed * 0.6 if confetti else 0), sprite, rng.uniform(0.35, 0.8), rng.uniform(-400, 400)))

    def draw(self, frame, t):
        dt = t - self.t0
        if dt < 0 or dt > self.life:
            return
        fade = 1 - prog(dt, self.life * 0.6, self.life)
        for vx, vy, sprite, size, spin in self.parts:
            x = self.x + vx * dt
            y = self.y + vy * dt + 0.5 * self.g * dt * dt
            put(frame, sprite, x, y, size * (0.6 + 0.4 * ease(dt / 0.25)), fade, spin * dt)


BURSTS = [
    Burst(4.85, 700, 1060, 26, 900, 1.0, seed=2),
    Burst(12.3, 700, 1250, 30, 1000, 1.1, seed=3),
    Burst(23.05, 540, 120, 90, 700, 3.2, gravity=900, confetti=True, seed=4),
    Burst(24.4, 540, 1150, 28, 820, 1.0, seed=5),
    Burst(27.45, 540, 600, 30, 700, 1.2, seed=6),
]
# Toques: (segundo, x, y) en unidades de la pantalla del teléfono.
TAPS = [(8.3, 180, 499), (10.95, 248, 31), (12.15, 180, 532), (14.35, 180, 454), (15.55, 300, 340),
        (16.95, 180, 227), (21.95, 180, 285), (22.75, 180, 605)]


# ---------- Textos ----------

def title_sprite(lines, size=84, colors=('#FFE3A3', '#FBCFE8', '#BDEBF5')):
    f = P.font('fredoka', size)
    lh = int(size * 1.18)
    widths = [f.getlength(line) for line in lines]
    img = Image.new('RGBA', (W, lh * len(lines) + 40))
    d = ImageDraw.Draw(img)
    for i, (line, w) in enumerate(zip(lines, widths)):
        y = 10 + i * lh
        d.rounded_rectangle([(W - w) / 2 - 22, y + size * 0.48, (W + w) / 2 + 22, y + size * 1.08], radius=size * 0.3, fill=colors[i % len(colors)])
        d.text((W / 2, y), line, font=f, fill=INK, anchor='ma')
    return img, lh


TITLES = [
    (0.35, 3.85, ['Cada pequeño reto', 'es una oportunidad', 'para crecer'], 150),
    (9.25, 13.9, ['Un espacio', 'para acompañar'], 150),
    (14.15, 22.9, ['Aprender', 'paso a paso'], 150),
    (27.55, 30.5, ['Warrior Kids —', 'cada paso cuenta'], 860),
]
TITLE_SPRITES = []
for start, end, lines, y in TITLES:
    rows = []
    for i, line in enumerate(lines):
        sprite, lh = title_sprite([line])
        rows.append((sprite, y + i * lh))
    TITLE_SPRITES.append((start, end, rows))


def draw_titles(frame, t):
    for start, end, rows in TITLE_SPRITES:
        if not (start <= t < end):
            continue
        out = 1 - prog(t, end - 0.3, end)
        for i, (sprite, y) in enumerate(rows):
            p = prog(t, start + i * 0.12, start + i * 0.12 + 0.45)
            put(frame, sprite, W / 2, y + sprite.height / 2 + 40 * (1 - ease(p)), 0.85 + 0.15 * ease_back(p), min(1, p * 2.5) * out)


# ---------- Voz, subtítulos y música ----------

VOICE = [
    (0.45, 'Acompañar también puede ser una aventura.', 'Acompañar también puede ser una aventura.'),
    (4.5, 'Con Warrior Kids, el tutor entra a la app,', 'Con Uórrior Kids, el tutor entra a la app,'),
    (9.4, 'cambia al perfil del menor', 'cambia al perfil del menor'),
    (14.35, 'y descubre actividades para hacer paso a paso.', 'y descubre actividades para hacer paso a paso.'),
    (27.4, 'Warrior Kids: cada paso cuenta.', 'Uórrior Kids: cada paso cuenta.'),
]
SR = 44100


def synth_voice(folder: Path) -> list[np.ndarray]:
    """Genera cada frase con la voz de Windows «Microsoft Sabina» (es-MX), sin conexión."""
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [{'path': str(folder / f'voz-{i}.wav'), 'text': spoken} for i, (_, _, spoken) in enumerate(VOICE)]
    spec = folder / 'voz.json'
    spec.write_text(json.dumps(jobs, ensure_ascii=False), encoding='utf-8')
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$s.SelectVoice('Microsoft Sabina Desktop'); $s.Rate = 1;"
        "$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(44100, "
        "[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono);"
        f"$jobs = Get-Content -Raw -Encoding UTF8 '{spec}' | ConvertFrom-Json;"
        "foreach ($j in $jobs) { $s.SetOutputToWaveFile($j.path, $fmt); $s.Speak($j.text) };"
        "$s.SetOutputToNull()"
    )
    subprocess.run(['powershell', '-NoProfile', '-Command', script], check=True)
    clips = []
    for job in jobs:
        with wave.open(job['path'], 'rb') as wf:
            data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        loud = np.nonzero(np.abs(data) > 0.01)[0]
        if len(loud):
            data = data[max(0, loud[0] - 400):loud[-1] + 2000]
        clips.append(data)
    return clips


def note(freq, dur, kind='pluck'):
    n = int(SR * dur)
    tt = np.arange(n) / SR
    if kind == 'pluck':
        wave_ = np.sin(2 * np.pi * freq * tt) + 0.35 * np.sin(4 * np.pi * freq * tt) + 0.12 * np.sin(6 * np.pi * freq * tt)
        env = np.exp(-tt * 7) * np.minimum(1, tt * 400)
    elif kind == 'bell':
        wave_ = np.sin(2 * np.pi * freq * tt) + 0.5 * np.sin(2 * np.pi * freq * 2.76 * tt) * np.exp(-tt * 6)
        env = np.exp(-tt * 3.2) * np.minimum(1, tt * 300)
    elif kind == 'bass':
        wave_ = np.sin(2 * np.pi * freq * tt) + 0.25 * np.sin(4 * np.pi * freq * tt)
        env = np.exp(-tt * 5) * np.minimum(1, tt * 300)
    else:  # pad
        wave_ = sum(np.sin(2 * np.pi * freq * m * tt) / (i + 1) for i, m in enumerate((1, 1.003, 0.997, 2)))
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (dur - tt) / 0.5)
    return (wave_ * env).astype(np.float32)


def add(buf, clip, start, gain):
    i = int(start * SR)
    if i >= len(buf):
        return
    clip = clip[:len(buf) - i]
    buf[i:i + len(clip)] += clip * gain


def noise(dur, decay, seed):
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    x = rng.standard_normal(n).astype(np.float32)
    x = np.diff(x, prepend=0)  # brillo tipo platillo
    return x * np.exp(-np.arange(n) / SR * decay)


def music() -> np.ndarray:
    total = int(SR * (DURATION + 0.5))
    buf = np.zeros(total, np.float32)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731 (nota MIDI a Hz)
    # Gancho: acordes suaves en menor.
    for start, chord_ in ((0.0, (57, 60, 64)), (2.0, (53, 57, 60))):
        for m in chord_:
            add(buf, note(hz(m), 2.3, 'pad'), start, 0.05)
    add(buf, note(hz(76), 1.5, 'bell'), 0.5, 0.06)
    add(buf, note(hz(74), 1.5, 'bell'), 2.5, 0.06)
    # Parte alegre: C - G - Am - F a 112 bpm.
    beat = 60 / 112
    prog_ = [(48, (60, 64, 67)), (43, (59, 62, 67)), (45, (57, 60, 64)), (41, (57, 60, 65))]
    t = 4.0
    bar = 0
    while t < 27.0:
        root, tones = prog_[bar % 4]
        if t >= 23.0:
            root, tones = ((41, (57, 60, 65)), (43, (59, 62, 67)))[bar % 2]
        for m in tones:
            add(buf, note(hz(m), beat * 4 + 0.3, 'pad'), t, 0.03)
        for b in range(4):
            bt = t + b * beat
            add(buf, note(hz(root), beat, 'bass'), bt, 0.2)
            if bt >= 4.6:
                kick = np.sin(2 * np.pi * np.cumsum(np.linspace(130, 45, int(SR * 0.25))) / SR) * np.exp(-np.arange(int(SR * 0.25)) / SR * 14)
                add(buf, kick.astype(np.float32), bt, 0.45)
            if bt >= 6.0 and b in (1, 3):
                add(buf, noise(0.18, 22, int(bt * 100)), bt, 0.14)
            for half in (0, 0.5):
                if bt + half * beat >= 8.0:
                    add(buf, noise(0.05, 80, int(bt * 1000 + half * 10)), bt + half * beat, 0.05)
            arp = tones[(b * 2) % 3] + 12, tones[(b * 2 + 1) % 3] + 12
            add(buf, note(hz(arp[0]), 0.35, 'pluck'), bt, 0.08)
            add(buf, note(hz(arp[1]), 0.35, 'pluck'), bt + beat / 2, 0.07)
        t += beat * 4
        bar += 1
    # Subida y celebración.
    riser = noise(1.0, 0, 9) * np.linspace(0, 1, int(SR * 1.0)) ** 2
    add(buf, riser.astype(np.float32), 22.0, 0.05)
    add(buf, noise(1.6, 3, 10), 23.0, 0.12)
    for i, m in enumerate((72, 76, 79, 84, 79, 84, 88)):
        add(buf, note(hz(m), 0.9, 'bell'), 23.0 + i * beat / 2, 0.08)
    # Cierre en Do mayor.
    for m in (48, 60, 64, 67, 72):
        add(buf, note(hz(m), 3.0, 'pad'), 27.0, 0.05)
    add(buf, note(hz(84), 2.5, 'bell'), 27.4, 0.08)
    add(buf, note(hz(79), 2.5, 'bell'), 28.0, 0.06)
    fade = np.ones(total, np.float32)
    fade[int(SR * 29.0):] = np.linspace(1, 0, total - int(SR * 29.0))
    buf *= fade
    return buf / max(1e-6, np.abs(buf).max())


def build_audio(path: Path, clips: list[np.ndarray]) -> list[tuple[float, float, str]]:
    total = int(SR * DURATION)
    music_buf = music()[:total]
    voice = np.zeros(total, np.float32)
    cues = []
    duck = np.ones(total, np.float32)
    for (start, text, _), clip in zip(VOICE, clips):
        add(voice, clip, start, 1.0)
        end = start + len(clip) / SR
        cues.append((start, min(DURATION, end + 0.25), text))
        a, b = int(start * SR), min(total, int(end * SR))
        duck[a:b] = 0.4
    kernel = np.ones(int(SR * 0.15), np.float32) / int(SR * 0.15)
    duck = np.convolve(duck, kernel, mode='same')
    voice /= max(1e-6, np.abs(voice).max())
    mix = music_buf * 0.85 * duck + voice * 0.95
    mix /= max(1.0, np.abs(mix).max() / 0.97)
    stereo = np.repeat((mix * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())
    return cues


def write_srt(path: Path, cues):
    def stamp(s):
        ms = int(round(s * 1000))
        return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
    path.write_text('\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n' for i, (a, b, text) in enumerate(cues, 1)), encoding='utf-8')


def subtitle_sprite(text):
    f = P.font('jak_b', 42)
    words, lines, line = text.split(), [], ''
    for word in words:
        test = f'{line} {word}'.strip()
        if f.getlength(test) > 880 and line:
            lines.append(line)
            line = word
        else:
            line = test
    lines.append(line)
    w = max(f.getlength(x) for x in lines) + 60
    h = len(lines) * 56 + 34
    img = Image.new('RGBA', (int(w), h))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=(15, 23, 42, 205))
    for i, x in enumerate(lines):
        d.text((w / 2, 17 + i * 56), x, font=f, fill='#FFFFFF', anchor='ma')
    return img


# ---------- Composición de cada fotograma ----------

def background(t):
    if t < 12.3:
        frame = ROOM.copy()
    elif t >= 13.1:
        frame = VIVID.copy()
    else:
        frame = ROOM.copy()
        r = ease(prog(t, 12.3, 13.1)) * 2300
        x, y = 700, 1250
        mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(mask).ellipse([x - r, y - r, x + r, y + r], fill=255)
        frame.paste(VIVID, (0, 0), mask)
    return frame


def desaturate(frame, amount):
    gray = frame.convert('L').convert('RGBA')
    dull = Image.blend(gray, frame, 1 - amount)
    return Image.blend(dull, Image.new('RGBA', frame.size, '#E9E4DC'), amount * 0.25)


def characters(frame, t):
    bob = math.sin(t * 3) * 4
    # Menor
    lift, scale = 0.0, 1.0
    if t < 4.0:
        expr, arms, look = 'unsure', ('head' if 0.8 <= t < 2.7 else 'down'), 6
        x = 400
    elif t < 12.5:
        expr, arms, look = 'neutral', 'down', 8
        x = lerp(400, 190, ease(prog(t, 4.0, 4.7)))
    elif t < 17.5:
        expr, look = 'happy', 6
        jump = prog(t, 12.6, 13.4)
        lift = math.sin(jump * math.pi) * 130 if 0 < jump < 1 else 0
        arms = 'up' if 0 < jump < 1 else 'down'
        x = 190
    elif t < 21.6:
        expr, arms, look = 'happy', 'forward', 0
        x = lerp(190, 330, ease(prog(t, 17.5, 17.9)))
    elif t < 23.05:
        expr, arms, look = 'happy', 'down', 6
        x = 330
    elif t < 27.2:
        expr, look = 'joy', 0
        jump = prog(t, 23.1, 23.8)
        lift = math.sin(jump * math.pi) * 160 if 0 < jump < 1 else abs(math.sin((t - 24.6) * 5)) * 30 if t > 24.6 else 0
        arms = 'five' if 24.05 <= t < 24.65 else 'up'
        x = lerp(330, 430, ease(prog(t, 23.8, 24.2)))
    else:
        expr, arms, look = 'joy', 'wave', 0
        x = lerp(430, 330, ease(prog(t, 27.2, 27.7)))
        scale = lerp(1.0, 0.74, ease(prog(t, 27.2, 27.7)))
    squat = 0.0
    if 17.9 <= t < 21.6:
        squat = 0.5 - 0.5 * math.cos((t - 17.9) / 1.25 * 2 * math.pi)
        if squat < 0.08:
            arms = 'down'
    sprite = kid(expr, arms, round(squat * 20), round(look), int(t * 12) % 12)
    kid_pos = (x, 1760 + (0 if lift else bob * 0.5), lift, scale)

    # Tutor
    tutor_pos = None
    if t >= 4.0:
        expr_t, look_t = 'happy', -6
        if t < 5.0:
            arms_t = 'phone'
        elif 17.5 <= t < 21.6:
            arms_t, expr_t = 'clap', 'joy'
        elif 24.05 <= t < 24.65:
            arms_t, expr_t = 'five', 'joy'
        elif 23.05 <= t < 27.2:
            arms_t, expr_t = 'up', 'joy'
        elif t >= 27.2:
            arms_t, expr_t = 'up', 'joy'
        else:
            arms_t = 'down'
        x_t = lerp(1260, 830, ease(prog(t, 4.0, 4.5)))
        if 17.5 <= t < 21.6:
            x_t = lerp(830, 620, ease(prog(t, 17.5, 17.9)))
        elif t >= 21.6:
            x_t = lerp(620, 660, ease(prog(t, 23.8, 24.2)))
        lift_t = 0.0
        if t >= 23.05:
            jump = prog(t, 23.3, 23.9)
            lift_t = math.sin(jump * math.pi) * 90 if 0 < jump < 1 else 0
        scale_t = 1.0
        if t >= 27.2:
            x_t = lerp(660, 760, ease(prog(t, 27.2, 27.7)))
            scale_t = lerp(1.0, 0.74, ease(prog(t, 27.2, 27.7)))
        tutor_pos = (tutor(expr_t, arms_t, int(t * 12) % 12, look_t), x_t, 1790, lift_t, scale_t)

    if tutor_pos:
        place(frame, tutor_pos[0], tutor_pos[1], tutor_pos[2], tutor_pos[3], tutor_pos[4])
    place(frame, sprite, kid_pos[0], kid_pos[1], kid_pos[2], kid_pos[3])


def render(t, cues_sprites=()):
    frame = background(t)

    # Gancho: tarjeta de la actividad y dudas del menor.
    if t < 4.4:
        a = 1 - prog(t, 3.9, 4.4)
        put(frame, CARD, 760, 1000 + math.sin(t * 2.2) * 14, 1.0, a * ease(prog(t, 0.1, 0.6)), -4)
        for qt, qx in ((0.9, 300), (1.7, 540), (2.5, 380)):
            if qt <= t < qt + 1.3:
                p = prog(t, qt, qt + 1.3)
                put(frame, QUESTION, qx, 1150 - 120 * p, 0.7 + 0.3 * ease_back(min(1, p * 4)), 1 - prog(p, 0.7, 1.0))

    characters(frame, t)

    # Corazones alrededor del menor y su tutor mientras hacen el ejercicio.
    if 18.2 <= t < 21.6:
        for i in range(5):
            p = ((t - 18.2) * 0.7 + i / 5) % 1
            put(frame, HEART, 300 + i * 95 + math.sin(t * 3 + i) * 20, 1350 - 260 * p, 0.6, 1 - p)

    # Teléfono: se despliega desde la mano del tutor.
    if 4.6 <= t < 23.55:
        cam = camera(t)
        alpha = 1 - prog(t, 23.25, 23.55)
        if t < 5.5:
            p = prog(t, 4.6, 5.45)
            put(frame, RING, 540, 1000, 0.2 + 2.6 * ease(p), (1 - p) * 0.9)
            put(frame, RING, 540, 1000, 0.1 + 2.0 * ease(prog(t, 4.75, 5.5)), (1 - prog(t, 4.75, 5.5)) * 0.7)
        if 17.8 <= t < 21.7 and not (19.2 <= t < 20.6):
            k, cx, cy, _ = cam
            for i in range(6):
                a = t * 1.6 + i * math.pi / 3
                put(frame, SPARKS[i], cx + math.cos(a) * 250 * k / 0.72, cy + math.sin(a) * 430 * k / 0.72, 0.55 + 0.2 * math.sin(t * 6 + i), 0.9)
        draw_phone(frame, screen_at(t), cam, alpha)
        for tap_t, fx, fy in TAPS:
            if tap_t <= t < tap_t + 0.45:
                p = prog(t, tap_t, tap_t + 0.45)
                x, y = phone_point(cam, fx, fy)
                put(frame, RING, x, y, (0.05 + 0.13 * ease(p)) * cam[0], 1 - p)

    for burst in BURSTS:
        burst.draw(frame, t)

    # Cierre: logo.
    if t >= 27.1:
        p = ease_back(prog(t, 27.15, 27.85))
        put(frame, LOGO_BIG, 540, 600 + math.sin(t * 2) * 8, 0.85 * p, 1)

    if t < 4.6:
        frame = desaturate(frame, 0.85 * (1 - ease(prog(t, 4.0, 4.6))))

    draw_titles(frame, t)
    for start, end, sprite in cues_sprites:
        if start <= t < end:
            a = min(prog(t, start, start + 0.15), 1 - prog(t, end - 0.15, end))
            put(frame, sprite, W / 2, 1800 - sprite.height / 2 + 30, 1, a)
    return frame


LOGO_BIG = P.LOGO.resize((520, 520), LANCZOS)


def cover() -> Image.Image:
    frame = VIVID.copy()
    put(frame, LOGO_BIG, 540, 470, 0.95)
    sprite, lh = title_sprite(['Cada paso'], size=128)
    put(frame, sprite, 540, 860)
    sprite, lh = title_sprite(['cuenta'], size=128, colors=('#FBCFE8',))
    put(frame, sprite, 540, 860 + lh)
    for i, (x, y, s) in enumerate(((150, 300, 0.9), (930, 380, 0.7), (180, 1180, 0.6), (900, 1120, 0.8), (540, 1240, 0.5))):
        put(frame, SPARKS[i % len(SPARKS)], x, y, s)
    place(frame, tutor('joy', 'five', 0, -6), 680, 1820)
    place(frame, kid('joy', 'five', 0, 0, 0), 430, 1800, 40)
    put(frame, SPARKS[0], 556, 1230, 1.3)
    return frame


def main():
    if len(sys.argv) > 2 and sys.argv[1] == '--fotos':
        folder = Path(sys.argv[2])
        folder.mkdir(parents=True, exist_ok=True)
        demo = [(0, 30, subtitle_sprite('Ejemplo de subtítulo para revisar el tamaño.'))]
        for t in (1.5, 4.9, 5.3, 7.2, 10.9, 11.9, 12.7, 13.6, 16.8, 18.6, 19.9, 22.6, 23.5, 24.4, 25.6, 28.6):
            render(t, demo).convert('RGB').save(folder / f'historia-{t:05.2f}.png')
        cover().convert('RGB').save(folder / 'portada.png')
        print(f'Fotogramas en {folder}')
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = OUT_DIR / 'tmp'
    print('Generando la voz en off…')
    clips = synth_voice(tmp)
    audio_path = tmp / 'audio.wav'
    cues = build_audio(audio_path, clips)
    for start, end, text in cues:
        print(f'  {start:5.2f}–{end:5.2f} s  {text}')
    write_srt(OUT_DIR / 'warrior-kids-historia.srt', cues)
    cue_sprites = [(a, b, subtitle_sprite(text)) for a, b, text in cues]

    cover().convert('RGB').save(OUT_DIR / 'portada.png')
    video_tmp = tmp / 'video.mp4'
    # 1080 no es múltiplo de 16; con bloques de 8 se conserva exactamente 1080x1920.
    writer = imageio.get_writer(str(video_tmp), fps=FPS, codec='libx264', quality=8, pixelformat='yuv420p', macro_block_size=8)
    frames = int(DURATION * FPS)
    for i in range(frames):
        writer.append_data(np.asarray(render(i / FPS, cue_sprites).convert('RGB')))
        if i % 150 == 0:
            print(f'{i}/{frames} fotogramas')
    writer.close()

    final = OUT_DIR / 'warrior-kids-historia.mp4'
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', str(video_tmp), '-i', str(audio_path),
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(final)], check=True)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    print(f'Video listo: {final}')


if __name__ == '__main__':
    main()
