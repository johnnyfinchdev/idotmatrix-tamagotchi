"""Dibuja la mascota en una rejilla de 32x32 píxeles."""
from __future__ import annotations

import io

from PIL import Image, ImageDraw

SIZE = 32
FRAMES = 4
FRAME_MS = 400

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BODY = {"feliz": (80, 220, 100), "triste": (60, 120, 255), "hambre": (255, 160, 0),
        "sucio": (150, 130, 60), "cansado": (170, 110, 220), "dormido": (90, 90, 200),
        "enfermo": (170, 200, 40)}


def draw_frame(pet, frame: int) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE), BLACK)
    d = ImageDraw.Draw(img)
    mood = pet.mood
    if mood == "muerto":
        _grave(d, frame)
        return img
    if mood == "huevo":
        wobble = (0, 1, 0, -1)[frame]
        d.ellipse((9 + wobble, 8, 22 + wobble, 27), fill=(250, 240, 210))
        for x, y in ((13, 13), (18, 18), (12, 21)):
            d.rectangle((x + wobble, y, x + 1 + wobble, y + 1), fill=(90, 200, 120))
        return img

    _bars(d, pet)
    bounce = frame % 2 if mood != "dormido" else 0
    half = 7 if pet.stage == "bebé" else 10
    cx, bottom = 15, 30
    top = bottom - half * 2 + 3 + bounce
    color = BODY[mood]
    d.ellipse((cx - half, top, cx + half, bottom), fill=color)
    eye_y = top + half - 2
    mouth_y = eye_y + 4

    for ex in (cx - 4, cx + 3):
        if mood == "dormido" or (mood == "feliz" and frame == 3):
            d.line((ex, eye_y + 1, ex + 1, eye_y + 1), fill=BLACK)
        else:
            d.rectangle((ex, eye_y, ex + 1, eye_y + 1), fill=BLACK)

    if mood == "feliz":
        d.line((cx - 2, mouth_y, cx + 2, mouth_y), fill=BLACK)
        d.point([(cx - 3, mouth_y - 1), (cx + 3, mouth_y - 1)], fill=BLACK)
    elif mood == "hambre":
        d.rectangle((cx - 1, mouth_y - 1, cx + 1, mouth_y + frame % 2), fill=BLACK)
    elif mood == "dormido":
        d.point((cx, mouth_y), fill=BLACK)
        _z(d, 24, 14 - frame)
    else:
        d.line((cx - 2, mouth_y, cx + 2, mouth_y), fill=BLACK)
        d.point([(cx - 3, mouth_y + 1), (cx + 3, mouth_y + 1)], fill=BLACK)

    if pet.sick:  # cruz roja
        d.rectangle((2, 11, 3, 16), fill=(255, 30, 30))
        d.rectangle((0, 13, 5, 14), fill=(255, 30, 30))
    if pet.poop:
        brown = (150, 90, 30)
        d.rectangle((26, 29, 31, 31), fill=brown)
        d.rectangle((27, 27, 30, 28), fill=brown)
        d.rectangle((28, 25, 29, 26), fill=brown)
        d.point((26 + frame, 22 - frame % 2), fill=WHITE)  # mosca
    return img


def _bars(d: ImageDraw.ImageDraw, pet) -> None:
    """Arriba: comida, ánimo, energía y salud, de izquierda a derecha."""
    stats = ((pet.hunger, (255, 160, 0)), (pet.happiness, (255, 60, 160)),
             (pet.energy, (0, 180, 255)), (pet.health, (255, 30, 30)))
    for i, (value, color) in enumerate(stats):
        x = i * 8 + 1
        d.rectangle((x, 0, x + 5, 1), fill=(40, 40, 40))
        width = round(value * 6 / 100)
        if width:
            d.rectangle((x, 0, x + width - 1, 1), fill=color)


def _z(d: ImageDraw.ImageDraw, x: int, y: int) -> None:
    d.line((x, y, x + 3, y), fill=WHITE)
    d.line((x + 3, y, x, y + 3), fill=WHITE)
    d.line((x, y + 3, x + 3, y + 3), fill=WHITE)


def _grave(d: ImageDraw.ImageDraw, frame: int) -> None:
    grey = (150, 150, 160)
    d.ellipse((8, 9, 23, 22), fill=grey)
    d.rectangle((8, 16, 23, 28), fill=grey)
    d.rectangle((15, 13, 16, 23), fill=BLACK)
    d.rectangle((12, 16, 19, 17), fill=BLACK)
    d.rectangle((3, 29, 28, 31), fill=(40, 120, 40))
    d.ellipse((24, 2 + frame, 28, 6 + frame), outline=WHITE)


def frames(pet) -> list[Image.Image]:
    return [draw_frame(pet, i) for i in range(FRAMES)]


def to_gif(pet) -> bytes:
    """GIF animado en bucle, listo para subir a la pantalla."""
    first, *rest = frames(pet)
    buf = io.BytesIO()
    first.save(buf, format="GIF", save_all=True, append_images=rest,
               duration=FRAME_MS, loop=0, disposal=2)
    return buf.getvalue()
