"""Video promocional de Warrior Kids en estilo ilustración vectorial flat 2D.

Las pantallas se redibujan con formas planas siguiendo las capturas reales de
promo/capturas/ (misma estructura, textos y botones), pero con datos ficticios.

Uso:
    python promo/generar_video.py            # genera promo/warrior-kids-promo.mp4
    python promo/generar_video.py --fotos D  # guarda fotogramas clave en la carpeta D
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pantallas
from pantallas import *  # noqa: F401,F403 (paleta, Canvas, pantallas y personajes)
from pantallas import ROOT, LOGO, font, icon, adult, child

OUT = ROOT / 'promo' / 'warrior-kids-promo.mp4'
W, H, FPS = 720, 1280, 30
DURATION = 33.5
PHONE_X, PHONE_Y, BEZEL = (W - SW - 24) // 2, 330, 12


def ease(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 1 - (1 - p) ** 3


def ease_back(p: float) -> float:
    p = max(0.0, min(1.0, p))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def prog(t: float, a: float, b: float) -> float:
    return max(0.0, min(1.0, (t - a) / (b - a)))


def with_alpha(img: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 1:
        return img
    out = img.copy()
    out.putalpha(out.getchannel('A').point(lambda v: int(v * max(0.0, alpha))))
    return out


# ---------- Fondo, teléfono, textos ----------

def blob(r: int, col: str) -> Image.Image:
    c = Canvas(r * 2, r * 2)
    c.circle(r, r, r, fill=col)
    return c.done()


BLOBS = [(blob(170, '#BDEBF5'), 40, 360, 0.0), (blob(130, '#FBD3E6'), 600, 520, 1.3), (blob(110, '#E2D9FF'), 90, 900, 2.1),
         (blob(150, '#FFE3A3'), 640, 980, 0.6), (blob(70, '#C8F0D8'), 580, 210, 2.7)]
CONFETTI = []
for i, (x, y, col) in enumerate([(120, 120, AMBER), (610, 120, PINK), (70, 640, CYAN), (660, 700, LILAC), (330, 70, GREEN), (40, 1080, PINK)]):
    c = Canvas(28, 28)
    if i % 2:
        icon(c, 'star', 14, 14, 22, col, 3)
    else:
        c.circle(14, 14, 8, fill=col)
    CONFETTI.append((c.done(), x, y, i))


def background(t: float) -> Image.Image:
    img = Image.new('RGBA', (W, H), CREAM)
    for sprite, x, y, phase in BLOBS:
        dx, dy = 18 * math.sin(t * 0.5 + phase), 14 * math.cos(t * 0.4 + phase)
        img.alpha_composite(sprite, (int(x - sprite.width / 2 + dx), int(y - sprite.height / 2 + dy)))
    for sprite, x, y, phase in CONFETTI:
        img.alpha_composite(sprite, (int(x), int(y + 8 * math.sin(t * 1.2 + phase))))
    ImageDraw.Draw(img).rectangle([0, 1200, W, H], fill=FLOOR)
    return img


def phone_frame() -> tuple[Image.Image, Image.Image, Image.Image]:
    c = Canvas(SW + BEZEL * 2 + 14, SH + BEZEL * 2 + 14)
    c.rr(14, 14, SW + BEZEL * 2, SH + BEZEL * 2, 50, fill='#F0D9A8')
    c.rr(0, 0, SW + BEZEL * 2, SH + BEZEL * 2, 50, fill=INK)
    frame = c.done()
    mask_c = Canvas(SW, SH)
    mask_c.rr(0, 0, SW, SH, 38, fill='#FFFFFF')
    mask = mask_c.done().getchannel('A')
    notch = Canvas(SW, 30)
    notch.rr(SW / 2 - 50, -10, 100, 30, 14, fill=INK)
    return frame, mask, notch.done()


def caption_sprite(lines: list[str]) -> Image.Image:
    c = Canvas(W, 210)
    y = 20
    for line in lines:
        w = c.width_of(line, 'fredoka', 52)
        c.rr((W - w) / 2 - 14, y + 34, w + 28, 26, 13, fill=FLOOR)
        c.text(W / 2, y, line, 'fredoka', 52, INK, 'ma')
        y += 70
    return c.done()


def ring_sprites() -> list[Image.Image]:
    out = []
    for k in range(12):
        p = k / 11
        c = Canvas(90, 90)
        c.circle(45, 45, 14 + 26 * p, fill=(255, 255, 255, int(110 * (1 - p))), outline=(255, 255, 255, int(230 * (1 - p))), width=3)
        out.append(c.done())
    return out


print('Dibujando pantallas y personajes…')
S_REGISTER = screen_register()
S_TUTOR, S_MENU, S_MANAGE = screen_tutor_home(), screen_tutor_menu(), screen_tutor_manage()
S_SHEET = sheet_picker()
S_CHILD, S_MOVE = screen_child_home(), screen_child_movement()
S_ACT, S_ACT_RUN = screen_activity(False), screen_activity(True)
PHONE, SCREEN_MASK, NOTCH = phone_frame()
ADULT = [adult(-55 + 20 * math.sin(k / 8 * 2 * math.pi)) for k in range(8)]
ADULT_IDLE = adult(70)
KID_WAVE = [child(0, -60 + 25 * math.sin(k / 8 * 2 * math.pi)) for k in range(8)]
KID_SQUAT = [child(0.5 - 0.5 * math.cos(k / 12 * 2 * math.pi), None) for k in range(12)]
KID_IDLE = child(0, None)
RINGS = ring_sprites()
CAPTIONS = [
    (3.0, 8.2, caption_sprite(['Crea tu cuenta'])),
    (8.2, 16.2, caption_sprite(['Explora la app'])),
    (16.2, 21.8, caption_sprite(['Cambia al perfil', 'del menor'])),
    (21.8, 29.6, caption_sprite(['Actividades para', 'aprender jugando'])),
]
LOGO_BIG = LOGO.resize((300, 300), LANCZOS)
# Toques en pantalla: (segundo, x, y) en coordenadas de la pantalla del teléfono.
TAPS = [(7.3, 180, 499), (10.4, 180, 737), (13.0, 252, 737), (16.15, 36, 737), (17.25, 248, 31),
        (18.6, 180, 532), (22.3, 180, 454), (23.85, 300, 340), (25.45, 180, 227)]


def slide(a: Image.Image, b: Image.Image, p: float, direction: int = 1) -> Image.Image:
    p = ease(p)
    out = Image.new('RGBA', (SW, SH))
    out.alpha_composite(a, (int(-direction * p * SW), 0))
    out.alpha_composite(b, (int(direction * (1 - p) * SW), 0))
    return out


def slide_up(a: Image.Image, b: Image.Image, p: float) -> Image.Image:
    out = a.copy()
    out.alpha_composite(b, (0, int((1 - ease(p)) * SH)))
    return out


def register_state(t: float) -> Image.Image:
    img = S_REGISTER.copy()
    d = ImageDraw.Draw(img)
    f = font('jak', 14)
    values = [('Mariana', 4.0, 4.8), ('familia@ejemplo.com', 5.0, 6.2), ('••••••••', 6.3, 6.8)]
    for i, ((x, y, placeholder), (value, a, b)) in enumerate(zip(REGISTER_FIELDS, values)):
        n = int(len(value) * prog(t, a, b))
        typed = value[:n]
        if typed:
            d.text((x, y), typed, font=f, fill='#0F172A', anchor='lm')
        elif placeholder:
            d.text((x, y), placeholder, font=f, fill='#94A3B8', anchor='lm')
        if a - 0.2 <= t <= b + 0.3 and int(t * 4) % 2 == 0:
            cx = x + (f.getlength(typed) if typed else 0) + 2
            d.line([(cx, y - 9), (cx, y + 9)], fill=AMBER, width=2)
    return img


def picker_state(t: float) -> Image.Image:
    base = S_TUTOR.copy()
    p = ease(prog(t, 17.4, 17.85))
    shade = Image.new('RGBA', (SW, SH), (5, 10, 20, int(150 * p)))
    base.alpha_composite(shade)
    base.alpha_composite(S_SHEET, (0, int((1 - p) * 380)))
    if t >= 18.6:
        d = ImageDraw.Draw(base)
        d.rounded_rectangle([16, 506, 344, 558], radius=16, outline=AMBER, width=3)
    return base


def activity_state(t: float) -> Image.Image:
    img = (S_ACT_RUN if t >= 25.6 else S_ACT).copy()
    secs = max(0, int(t - 25.6)) if t >= 25.6 else 0
    ImageDraw.Draw(img).text((180, 160), f'00:{secs:02d}', font=font('jak_b', 14), fill=N_TEXT, anchor='mm')
    return img


def screen_at(t: float) -> Image.Image:
    if t < 8.2:
        return register_state(t)
    if t < 8.7:
        return slide(register_state(8.2), S_TUTOR, prog(t, 8.2, 8.7))
    if t < 10.6:
        return S_TUTOR
    if t < 11.1:
        return slide(S_TUTOR, S_MENU, prog(t, 10.6, 11.1))
    if t < 13.2:
        return S_MENU
    if t < 13.7:
        return slide(S_MENU, S_MANAGE, prog(t, 13.2, 13.7))
    if t < 16.3:
        return S_MANAGE
    if t < 16.75:
        return slide(S_MANAGE, S_TUTOR, prog(t, 16.3, 16.75), direction=-1)
    if t < 17.4:
        return S_TUTOR
    if t < 19.0:
        return picker_state(t)
    if t < 19.5:
        return Image.blend(picker_state(19.0), S_CHILD, ease(prog(t, 19.0, 19.5)))
    if t < 22.5:
        return S_CHILD
    if t < 23.0:
        return slide(S_CHILD, S_MOVE, prog(t, 22.5, 23.0))
    if t < 24.05:
        return S_MOVE
    if t < 24.6:
        return slide_up(S_MOVE, activity_state(24.6), prog(t, 24.05, 24.6))
    return activity_state(t)


def paste_center(frame: Image.Image, sprite: Image.Image, cx: float, cy: float, scale: float = 1.0, alpha: float = 1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if abs(scale - 1) > 0.001:
        sprite = sprite.resize((max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))), LANCZOS)
    frame.alpha_composite(with_alpha(sprite, alpha), (int(cx - sprite.width / 2), int(cy - sprite.height / 2)))


def text_sprite(txt: str, kind: str, size: int, col: str) -> Image.Image:
    f = font(kind, size)
    box = f.getbbox(txt)
    img = Image.new('RGBA', (box[2] - box[0] + 20, box[3] - box[1] + 30))
    ImageDraw.Draw(img).text((10 - box[0], 10 - box[1]), txt, font=f, fill=col)
    return img


TITLE = text_sprite('Warrior Kids', 'fredoka', 68, INK)
TAGLINE = text_sprite('CRECEMOS EN FAMILIA', 'jak_b', 22, '#7A6A4F')
CLOSING = text_sprite('Warrior Kids — aprender juntos', 'fredoka', 44, INK)
NOTE = text_sprite('Pantallas reales de la app · datos de ejemplo', 'jak_sb', 17, '#8A7650')


def render(t: float) -> Image.Image:
    frame = background(t)

    # Intro: logo y nombre.
    if t < 3.2:
        out = ease(prog(t, 2.5, 3.1))
        pop = ease_back(prog(t, 0.2, 0.9))
        paste_center(frame, LOGO_BIG, W / 2, 520 - 120 * out, 0.85 * pop, 1 - out)
        paste_center(frame, TITLE, W / 2, 760 - 120 * out, 1, prog(t, 0.8, 1.3) * (1 - out))
        paste_center(frame, TAGLINE, W / 2, 830 - 120 * out, 1, prog(t, 1.2, 1.7) * (1 - out))

    # Teléfono con la pantalla de la app.
    if 2.7 <= t < 30.3:
        rise = ease(prog(t, 2.7, 3.3))
        leave = ease(prog(t, 29.6, 30.2))
        y = int(PHONE_Y + (1 - rise) * 1000 + leave * 1000)
        frame.alpha_composite(PHONE, (PHONE_X, y))
        screen = screen_at(t).copy()
        screen.alpha_composite(NOTCH, (0, 0))
        frame.paste(screen, (PHONE_X + BEZEL, y + BEZEL), SCREEN_MASK)
        for tap_t, tx, ty in TAPS:
            if tap_t <= t < tap_t + 0.4:
                k = min(11, int((t - tap_t) / 0.4 * 12))
                paste_center(frame, RINGS[k], PHONE_X + BEZEL + tx, y + BEZEL + ty)

    # Frases en pantalla.
    for start, end, sprite in CAPTIONS:
        if start <= t < end:
            a = ease(prog(t, start, start + 0.4)) * (1 - prog(t, end - 0.3, end))
            frame.alpha_composite(with_alpha(sprite, a), (0, int(90 + 30 * (1 - ease(prog(t, start, start + 0.4))))))

    # Personajes.
    if t >= 3.2:
        enter = ease(prog(t, 3.2, 3.8))
        sprite = ADULT[int(t * 10) % 8] if (3.6 <= t < 6.0 or 30.6 <= t) else ADULT_IDLE
        x = -230 + enter * 222
        frame.alpha_composite(sprite, (int(x), 1212 - sprite.height))
    if t >= 19.2:
        enter = ease(prog(t, 19.2, 19.8))
        if 25.6 <= t < 29.8:
            sprite = KID_SQUAT[int((t - 25.6) * 10) % 12]
        elif 19.6 <= t < 21.6 or t >= 30.6:
            sprite = KID_WAVE[int(t * 10) % 8]
        else:
            sprite = KID_IDLE
        x = W + 10 - enter * (sprite.width + 6)
        frame.alpha_composite(sprite, (int(x), 1212 - sprite.height))

    if 3.4 <= t < 29.8:
        paste_center(frame, NOTE, W / 2, 1246, 1, prog(t, 3.4, 3.8) * (1 - prog(t, 29.5, 29.8)))

    # Cierre: logo y frase.
    if t >= 30.0:
        pop = ease_back(prog(t, 30.2, 30.9))
        paste_center(frame, LOGO_BIG, W / 2, 500, pop, 1)
        paste_center(frame, CLOSING, W / 2, 760, 1, prog(t, 30.8, 31.4))
        paste_center(frame, TAGLINE, W / 2, 822, 1, prog(t, 31.2, 31.8))
    return frame


def main():
    if len(sys.argv) > 2 and sys.argv[1] == '--fotos':
        folder = Path(sys.argv[2])
        folder.mkdir(parents=True, exist_ok=True)
        for t in (1.5, 5.5, 7.35, 9.5, 12.0, 15.0, 17.9, 18.7, 20.5, 23.5, 24.9, 27.4, 32.5):
            render(t).convert('RGB').save(folder / f'fotograma-{t:05.2f}.png')
        print(f'Fotogramas en {folder}')
        return
    frames = int(DURATION * FPS)
    writer = imageio.get_writer(str(OUT), fps=FPS, codec='libx264', quality=8, pixelformat='yuv420p', macro_block_size=16)
    for i in range(frames):
        writer.append_data(np.asarray(render(i / FPS).convert('RGB')))
        if i % 150 == 0:
            print(f'{i}/{frames} fotogramas')
    writer.close()
    print(f'Video listo: {OUT}')


if __name__ == '__main__':
    main()
