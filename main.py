"""Tamagotchi para pantallas iDotMatrix de 32x32 (Android / escritorio)."""
import asyncio
import os

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics.texture import Texture
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.utils import platform

from tamagotchi import sprites
from tamagotchi.display import Display, fix_android_client
from tamagotchi.pet import Pet

REACTION_SECONDS = 6

STATS = (("Comida", "hunger"), ("Ánimo", "happiness"), ("Energía", "energy"),
         ("Higiene", "hygiene"), ("Salud", "health"))


class TamagotchiApp(App):
    title = "Tamagotchi iDotMatrix"

    def build(self):
        if platform == "android":
            # Las clases Java de bleak deben cargarse desde el hilo principal
            import bleak.backends.p4android.scanner  # noqa: F401
            from bleak.backends.p4android.client import BleakClientP4Android

            fix_android_client(BleakClientP4Android)
        self.loop = asyncio.get_running_loop()
        self.save_path = os.path.join(self.user_data_dir, "pet.json")
        self.pet = Pet.load(self.save_path)
        self.display = Display(os.path.join(self.user_data_dir, "pet.gif"), self.set_status)
        self.frame = 0
        self.sent = None
        self.reaction = None
        self.reaction_timer = None

        root = BoxLayout(orientation="vertical", padding="12dp", spacing="8dp")
        self.header = Label(size_hint_y=None, height="32dp", font_size="18sp")
        self.screen = Image(fit_mode="contain")
        self.message = Label(size_hint_y=None, height="32dp")
        root.add_widget(self.header)
        root.add_widget(self.screen)
        root.add_widget(self.message)

        stats = GridLayout(cols=2, size_hint_y=None, height="120dp")
        self.bars = {}
        for text, attr in STATS:
            stats.add_widget(Label(text=text, size_hint_x=0.3))
            self.bars[attr] = ProgressBar(max=100)
            stats.add_widget(self.bars[attr])
        root.add_widget(stats)

        buttons = GridLayout(cols=3, size_hint_y=None, height="150dp", spacing="6dp")
        for text, action in (("Comer", "feed"), ("Jugar", "play"), ("Limpiar", "clean"),
                             ("Dormir", "toggle_sleep"), ("Medicina", "medicine")):
            buttons.add_widget(Button(text=text, on_release=lambda _, a=action: self.act(a)))
        buttons.add_widget(Button(text="Nueva", on_release=lambda _: self.new_pet()))
        buttons.add_widget(Button(text="Conectar", on_release=lambda _: self.connect()))
        root.add_widget(buttons)
        self.status = Label(text="Sin pantalla conectada", size_hint_y=None,
                            height="72dp", halign="center", valign="middle")
        self.status.bind(size=lambda label, size: setattr(label, "text_size", size))
        root.add_widget(self.status)

        Clock.schedule_interval(lambda _: self.refresh(), 30)
        self.refresh()
        self.animate(0)
        return root

    def refresh(self):
        self.pet.update()
        self.pet.save(self.save_path)
        hours = int(self.pet.age // 3600)
        self.header.text = f"{self.pet.name} · {self.pet.stage} · {hours} h · {self.pet.mood}"
        for attr, bar in self.bars.items():
            bar.value = getattr(self.pet, attr)
        self.images = sprites.frames(self.pet, self.reaction)
        gif = sprites.to_gif(self.pet, self.reaction)
        if gif != self.sent:  # sólo se envía por Bluetooth si cambia el dibujo
            self.sent = gif
            self.display.show(gif)

    def animate(self, _dt):
        self.frame = (self.frame + 1) % len(self.images)
        img = self.images[self.frame]
        texture = Texture.create(size=img.size, colorfmt="rgb")
        texture.mag_filter = "nearest"
        texture.blit_buffer(img.tobytes(), colorfmt="rgb", bufferfmt="ubyte")
        texture.flip_vertical()
        self.screen.texture = texture
        Clock.schedule_once(self.animate, sprites.frame_ms(self.pet, self.reaction) / 1000)

    def act(self, action):
        self.pet.update()
        self.message.text, reaction = self.pet.act(action)
        self.react(reaction)

    def react(self, reaction):
        """Muestra unos segundos la animación de respuesta a una acción."""
        if self.reaction_timer:
            self.reaction_timer.cancel()
        self.reaction = reaction
        if reaction:
            self.reaction_timer = Clock.schedule_once(
                lambda _: self.react(None), REACTION_SECONDS)
        self.refresh()

    def new_pet(self):
        if self.pet.alive:
            self.message.text = f"{self.pet.name} sigue vivo. No lo abandones."
            return
        self.pet = Pet.new()
        self.message.text = "¡Un huevo nuevo! Eclosiona en un minuto."
        self.refresh()

    def connect(self):
        if platform != "android":
            self._start_connect()
            return
        from android.permissions import request_permissions

        def done(_permissions, results):
            # Android llama desde otro hilo: se vuelve al del bucle
            if results and all(results):
                self.loop.call_soon_threadsafe(self._start_connect)
            else:
                self.loop.call_soon_threadsafe(
                    self.set_status, "Faltan permisos de Bluetooth y ubicación")

        request_permissions(self._permissions(), done)

    @staticmethod
    def _permissions():
        from jnius import autoclass

        names = ["ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION"]
        if autoclass("android.os.Build$VERSION").SDK_INT >= 31:
            names += ["BLUETOOTH_SCAN", "BLUETOOTH_CONNECT"]
        return [f"android.permission.{n}" for n in names]

    def _start_connect(self):
        self.sent = None
        self.refresh()
        self.display.connect()

    def set_status(self, text):
        self.status.text = text

    def on_pause(self):
        self.pet.save(self.save_path)
        return True

    def on_resume(self):
        self.refresh()

    def on_stop(self):
        self.pet.save(self.save_path)


async def main():
    app = TamagotchiApp()
    await app.async_run(async_lib="asyncio")
    await asyncio.wait_for(app.display.disconnect(), timeout=3)


if __name__ == "__main__":
    asyncio.run(main())
