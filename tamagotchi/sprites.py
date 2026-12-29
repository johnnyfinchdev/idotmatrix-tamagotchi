"""Elige la animación de la mascota y le añade lo propio de este juego."""
from __future__ import annotations

import io

from PIL import Image, ImageDraw

from . import webpet

SIZE = webpet.SIZE
FRAMES = 4

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


def state_for(pet) -> str:
    """Animación de idotmatrix-web que corresponde al estado de la mascota."""
    mood = pet.mood
    if mood == "dormido":
        return "dormir"
    if mood == "enfermo":
        return "triste"
    if mood == "feliz":
        content = min(pet.hunger, pet.happiness, pet.hygiene) > 65
        return "feliz" if content else "normal"
    return mood


def frame_ms(pet, reaction: str | None = None) -> int:
    if pet.mood in ("muerto", "huevo"):
        return 400
    return webpet.speed(reaction or state_for(pet))


def draw_frame(pet, frame: int, reaction: str | None = None,
               bars: bool = True) -> Image.Image:
    mood = pet.mood
    if mood in ("muerto", "huevo"):  # no existen en idotmatrix-web
        img = Image.new("RGB", (SIZE, SIZE), BLACK)
        d = ImageDraw.Draw(img)
        (_grave if mood == "muerto" else _egg)(d, frame)
        return img

    img = webpet.frame(reaction or state_for(pet), frame)
    d = ImageDraw.Draw(img)
    if bars:
        _bars(d, pet)
    if reaction:
        return img
    if pet.sick:  # cruz roja
        d.rectangle((2, 11, 3, 16), fill=(255, 30, 30))
        d.rectangle((0, 13, 5, 14), fill=(255, 30, 30))
    if pet.poop:
        brown = (150, 90, 30)
        d.rectangle((26, 29, 31, 31), fill=brown)
        d.rectangle((27, 27, 30, 28), fill=brown)
        d.rectangle((28, 25, 29, 26), fill=brown)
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


def _egg(d: ImageDraw.ImageDraw, frame: int) -> None:
    wobble = (0, 1, 0, -1)[frame]
    d.ellipse((9 + wobble, 8, 22 + wobble, 27), fill=(250, 240, 210))
    for x, y in ((13, 13), (18, 18), (12, 21)):
        d.rectangle((x + wobble, y, x + 1 + wobble, y + 1), fill=(90, 200, 120))


def _grave(d: ImageDraw.ImageDraw, frame: int) -> None:
    grey = (150, 150, 160)
    d.ellipse((8, 9, 23, 22), fill=grey)
    d.rectangle((8, 16, 23, 28), fill=grey)
    d.rectangle((15, 13, 16, 23), fill=BLACK)
    d.rectangle((12, 16, 19, 17), fill=BLACK)
    d.rectangle((3, 29, 28, 31), fill=(40, 120, 40))
    d.ellipse((24, 2 + frame, 28, 6 + frame), outline=WHITE)


def frames(pet, reaction: str | None = None, bars: bool = True) -> list[Image.Image]:
    return [draw_frame(pet, i, reaction, bars) for i in range(FRAMES)]


def to_gif(pet, reaction: str | None = None) -> bytes:
    """GIF animado en bucle, listo para subir a la pantalla."""
    first, *rest = frames(pet, reaction)
    buf = io.BytesIO()
    first.save(buf, format="GIF", save_all=True, append_images=rest,
               duration=frame_ms(pet, reaction), loop=0, disposal=2)
    return buf.getvalue()
