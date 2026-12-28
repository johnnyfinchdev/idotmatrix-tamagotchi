"""Animaciones del bicho de idotmatrix-web (https://github.com/johnnyfinchdev/idotmatrix-web).

Traducción a Python de la función `frame()` de su index.html (GPL-3.0).
`tests/frames_web.json` comprueba que coincide píxel a píxel con el original.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

SIZE = 32
STATES = ("normal", "feliz", "dormir", "hambre", "sucio", "cansado", "triste",
          "comer", "jugar", "banar", "no")
SPEED = {"dormir": 600, "normal": 500, "comer": 300, "jugar": 180, "banar": 220,
         "cansado": 600}
DEFAULT_SPEED = 350


def speed(state: str) -> int:
    return SPEED.get(state, DEFAULT_SPEED)


def _rgb(color: str) -> tuple[int, ...]:
    digits = color[1:]
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))


def frame(state: str, f: int) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE))
    d = ImageDraw.Draw(img)

    def rect(c, x, y, w=1, h=1):
        if w > 0 and h > 0:
            d.rectangle((x, y, x + w - 1, y + h - 1), fill=_rgb(c))

    def disc(c, cx, cy, rx, ry=None):
        ry = rx if ry is None else ry
        for dy in range(-ry, ry + 1):
            # floor(v + 0.5) redondea como Math.round de JavaScript
            x = math.floor(rx * math.sqrt(1 - (dy / (ry + 0.5)) ** 2) + 0.5)
            rect(c, cx - x, cy + dy, 2 * x, 1)

    def heart(hx, hy):
        rect("#f36", hx, hy, 2)
        rect("#f36", hx + 3, hy, 2)
        rect("#f36", hx, hy + 1, 5)
        rect("#f36", hx + 1, hy + 2, 3)
        rect("#f36", hx + 2, hy + 3)

    def zed(zx, zy):
        rect("#9cf", zx, zy, 3)
        rect("#9cf", zx + 1, zy + 1)
        rect("#9cf", zx, zy + 2, 3)

    odd = f % 2
    rect("#000", 0, 0, 32, 32)
    rect("#112" if state == "dormir" else "#153", 0, 29, 32, 3)
    if state == "jugar":
        jump = (0, 4, 6, 4)[f]
    elif state == "feliz":
        jump = (0, 2, 0, 0)[f]
    else:
        jump = 0
    x = 13 if state == "jugar" else 16
    y = 20 - jump + (int(f > 1) if state in ("dormir", "normal") else 0)
    body = {"sucio": "#7a9", "hambre": "#4a9"}.get(state, "#2dd4bf")

    disc(body, x - 6, y - 8, 2, 3)  # orejas
    disc(body, x + 6, y - 8, 2, 3)
    disc(body, x, y, 10, 8)
    disc("#bff7ee", x, y + 4, 5, 3)  # tripa
    rect("#178", x - 6, y + 8, 4, 2)  # pies
    rect("#178", x + 2, y + 8, 4, 2)

    for ex in (x - 4, x + 4):  # ojos
        if state in ("dormir", "banar") or (state == "normal" and f == 3):
            rect("#033", ex - 1, y - 2, 3, 1)
        elif state in ("feliz", "jugar"):
            rect("#033", ex, y - 3)
            rect("#033", ex - 1, y - 2)
            rect("#033", ex + 1, y - 2)
        else:
            rect("#fff", ex - 1, y - 3, 3, 3)
            rect("#033", ex, y - 2, 2, 1 if state == "cansado" else 2)
            if state == "cansado":
                rect(body, ex - 1, y - 3, 3, 1)
    if state != "dormir":  # mofletes
        rect("#f77", x - 8, y + 1, 2, 1)
        rect("#f77", x + 6, y + 1, 2, 1)

    if state == "comer":
        rect("#500", x - 2, y + 1, 4, 1 if odd else 3)
    elif state in ("triste", "hambre", "sucio", "no"):
        rect("#033", x - 1, y + 1, 2)
        rect("#033", x - 2, y + 2)
        rect("#033", x + 1, y + 2)
    elif state in ("feliz", "jugar"):
        rect("#500", x - 2, y + 1, 4, 2)
    else:
        rect("#033", x - 1, y + 1, 2)

    if state == "feliz":
        heart(24, (5, 4, 3, 2)[f])
    if state == "dormir":
        zed(24, 9 - f)
        if f > 1:
            zed(28, 6 - f)
        disc("#ddb", 5, 5, 3)  # luna
        disc("#000", 7, 4, 3)
    if state == "comer":
        r = (4, 3, 2, 0)[f]
        if r:
            disc("#e33", 27, 24, r)
            rect("#3a3", 27, 24 - r - 2, 2, 2)
    if state == "jugar":
        disc("#fd0", 27, (24, 14, 8, 15)[f], 3)
    if state == "banar":
        for bx, by in ((4, 24), (27, 20), (8, 10), (23, 8), (16, 27), (2, 14)):
            yy = (by - f * 3 + 32) % 30
            disc("#8df", bx, yy, 2)
            rect("#fff", bx - 1, yy - 1)
    if state == "hambre":
        disc("#ddd", 26, 6, 5, 4)
        rect("#ddd", 22, 10, 2, 2)
        if odd:
            disc("#e33", 26, 6, 2)
    if state == "sucio":
        for sx, sy in ((9, 17), (21, 23), (19, 14)):
            rect("#863", sx, sy, 3, 2)
        rect("#bb8", 4 + odd, 8)
        rect("#bb8", 27 - odd, 11)
    if state == "triste":
        rect("#4af", x - 5, y + (0, 2, 4, 6)[f], 2, 2)
    if state == "cansado" and odd:
        zed(25, 7)
    if state == "no":
        for i in range(6):
            rect("#f44", 24 + i, 3 + i)
            rect("#f44", 29 - i, 3 + i)
    return img
