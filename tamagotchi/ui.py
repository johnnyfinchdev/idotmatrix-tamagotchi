"""Componentes visuales de la app."""
from __future__ import annotations

from kivy.graphics import Color, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.properties import ColorProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as rgb

BACKGROUND = rgb("#10131c")
CARD = rgb("#1b2030")
TRACK = rgb("#2b3146")
TEXT = rgb("#f2f4fa")
MUTED = rgb("#98a1bb")
ORANGE, PINK, BLUE = rgb("#ffa531"), rgb("#ff5fa2"), rgb("#35b8ff")
TEAL, RED, GREEN = rgb("#2dd4bf"), rgb("#ff5a5f"), rgb("#4cd47a")
PURPLE, GREY = rgb("#8b7cf6"), rgb("#3a425c")


def shade(color, factor: float):
    return [color[0] * factor, color[1] * factor, color[2] * factor, color[3]]


class Card(BoxLayout):
    """Caja con fondo redondeado."""

    color = ColorProperty(CARD)

    def __init__(self, radius=18, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._color = Color(rgba=self.color)
            self._rect = RoundedRectangle(radius=[dp(radius)])
        self.bind(pos=self._update, size=self._update, color=self._update)

    def _update(self, *_):
        self._color.rgba = self.color
        self._rect.pos, self._rect.size = self.pos, self.size


class Text(Label):
    """Etiqueta que respeta la alineación dentro de su hueco."""

    def __init__(self, **kwargs):
        kwargs.setdefault("color", TEXT)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.bind(size=lambda label, size: setattr(label, "text_size", size))


class Bar(Widget):
    """Barra de estado gruesa (de 0 a 100)."""

    value = NumericProperty(0)

    def __init__(self, color, **kwargs):
        super().__init__(**kwargs)
        self.base = color
        with self.canvas:
            Color(rgba=TRACK)
            self._track = RoundedRectangle()
            self._color = Color(rgba=color)
            self._fill = RoundedRectangle()
        self.bind(pos=self._update, size=self._update, value=self._update)

    def _update(self, *_):
        height = min(self.height, dp(18))
        y = self.center_y - height / 2
        radius = [height / 2]
        self._track.pos, self._track.size = (self.x, y), (self.width, height)
        self._track.radius = radius
        fraction = max(0.0, min(1.0, self.value / 100))
        width = max(height, self.width * fraction) if fraction else 0
        self._fill.pos, self._fill.size = (self.x, y), (width, height)
        self._fill.radius = radius
        # Por debajo de 30 se pone en rojo para que se vea de un vistazo
        self._color.rgba = RED if self.value < 30 else self.base


class StatRow(BoxLayout):
    def __init__(self, title, color, **kwargs):
        super().__init__(spacing=dp(10), **kwargs)
        self.add_widget(Text(text=title, halign="left", size_hint_x=None,
                             width=dp(72), font_size=sp(14)))
        self.bar = Bar(color)
        self.number = Text(halign="right", size_hint_x=None, width=dp(34),
                           font_size=sp(14), bold=True)
        self.add_widget(self.bar)
        self.add_widget(self.number)

    def set(self, value: float) -> None:
        self.bar.value = value
        self.number.text = str(round(value))


class RoundButton(Button):
    color_base = ColorProperty(GREY)

    def __init__(self, **kwargs):
        super().__init__(background_normal="", background_down="",
                         background_disabled_normal="", background_color=(0, 0, 0, 0),
                         bold=True, font_size=sp(15), **kwargs)
        with self.canvas.before:
            self._color = Color()
            self._rect = RoundedRectangle(radius=[dp(14)])
        self.bind(pos=self._update, size=self._update, state=self._update,
                  disabled=self._update, color_base=self._update)
        self._update()

    def _update(self, *_):
        factor = 0.35 if self.disabled else 0.6 if self.state == "down" else 0.85
        self._color.rgba = shade(self.color_base, factor)
        self._rect.pos, self._rect.size = self.pos, self.size


class PixelScreen(Image):
    """Vista ampliada de la pantalla de 32x32, sin suavizar."""

    def __init__(self, **kwargs):
        super().__init__(fit_mode="contain", **kwargs)

    def show(self, img) -> None:
        texture = Texture.create(size=img.size, colorfmt="rgb")
        texture.mag_filter = "nearest"
        texture.blit_buffer(img.tobytes(), colorfmt="rgb", bufferfmt="ubyte")
        texture.flip_vertical()
        self.texture = texture
