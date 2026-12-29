"""Tamagotchi para pantallas iDotMatrix de 32x32 (Android / escritorio)."""
import asyncio
import os

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.logger import Logger
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.utils import platform

from tamagotchi import android_widget, sprites, ui
from tamagotchi.display import Display, fix_android_client
from tamagotchi.pet import Pet

REACTION_SECONDS = 6
MESSAGE_SECONDS = 5
REFRESH_SECONDS = 5

STATS = (("Comida", "hunger", ui.ORANGE), ("Ánimo", "happiness", ui.PINK),
         ("Energía", "energy", ui.BLUE), ("Higiene", "hygiene", ui.TEAL),
         ("Salud", "health", ui.GREEN))
ACTIONS = (("Comer", "feed", ui.ORANGE), ("Jugar", "play", ui.PINK),
           ("Limpiar", "clean", ui.TEAL), ("Dormir", "toggle_sleep", ui.PURPLE),
           ("Medicina", "medicine", ui.RED))
MOODS = {"muerto": "Ha fallecido", "huevo": "A punto de nacer", "dormido": "Durmiendo",
         "enfermo": "Está enfermo", "hambre": "Tiene hambre", "sucio": "Necesita limpieza",
         "cansado": "Tiene sueño", "triste": "Está triste", "feliz": "Está feliz"}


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
        self.stamp = None  # fecha del último guardado propio
        self.widget_state = None
        self.display = Display(self.set_status)
        self.frame = 0
        self.sent = None
        self.reaction = None
        self.reaction_timer = None
        self.message_timer = None
        Window.clearcolor = ui.BACKGROUND

        root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(52))
        self.name_label = ui.Text(font_size=sp(24), bold=True)
        self.mood_label = ui.Text(font_size=sp(14), color=ui.MUTED)
        header.add_widget(self.name_label)
        header.add_widget(self.mood_label)
        root.add_widget(header)

        screen_card = ui.Card(padding=dp(10), color=(0, 0, 0, 1))
        self.screen = ui.PixelScreen()
        screen_card.add_widget(self.screen)
        root.add_widget(screen_card)

        self.message = ui.Text(size_hint_y=None, height=dp(24), font_size=sp(15))
        root.add_widget(self.message)

        stats = ui.Card(orientation="vertical", padding=(dp(14), dp(8)),
                        size_hint_y=None, height=dp(156))
        self.rows = {}
        for text, attr, color in STATS:
            self.rows[attr] = ui.StatRow(text, color)
            stats.add_widget(self.rows[attr])
        root.add_widget(stats)

        grid = GridLayout(cols=3, size_hint_y=None, height=dp(112), spacing=dp(8))
        self.buttons = {}
        for text, action, color in ACTIONS:
            button = ui.RoundButton(text=text, color_base=color)
            button.bind(on_release=lambda _, a=action: self.act(a))
            self.buttons[action] = button
            grid.add_widget(button)
        self.new_button = ui.RoundButton(text="Nueva")
        self.new_button.bind(on_release=lambda _: self.new_pet())
        grid.add_widget(self.new_button)
        root.add_widget(grid)

        panel = ui.Card(padding=dp(8), spacing=dp(8), size_hint_y=None, height=dp(72))
        self.status = ui.Text(text="Sin pantalla conectada", halign="left",
                              font_size=sp(13), color=ui.MUTED)
        self.connect_button = ui.RoundButton(text="Conectar", color_base=ui.BLUE,
                                             size_hint_x=None, width=dp(112))
        self.connect_button.bind(on_release=lambda _: self.connect())
        panel.add_widget(self.status)
        panel.add_widget(self.connect_button)
        root.add_widget(panel)

        Clock.schedule_interval(lambda _: self.tick(), REFRESH_SECONDS)
        self.refresh()
        self.animate(0)
        android_widget.listen(self.widget_action, self.loop)
        return root

    def widget_action(self, action):
        """Botones del widget que necesitan la app: conectar y mascota nueva."""
        self.sync()
        if action == "connect":
            self.connect()
        elif action == "new":
            self.new_pet()

    def sync(self):
        """Si el widget ha cambiado la partida, se usa la suya."""
        try:
            changed = os.stat(self.save_path).st_mtime_ns != self.stamp
        except OSError:
            return
        if changed and self.stamp is not None:
            self.pet = Pet.load(self.save_path)

    def tick(self):
        self.refresh()
        if self.display.connected:
            self.display.check()

    def refresh(self):
        self.sync()
        self.pet.update()
        self.save()
        pet = self.pet
        hours = int(pet.age // 3600)
        age = f"{hours} h" if hours < 48 else f"{hours // 24} días"
        self.name_label.text = pet.name
        self.mood_label.text = f"{pet.stage.capitalize()} · {age} · {MOODS[pet.mood]}"
        for attr, row in self.rows.items():
            row.set(getattr(pet, attr))
        unavailable = not pet.alive or pet.stage == "huevo"
        for button in self.buttons.values():
            button.disabled = unavailable
        self.buttons["toggle_sleep"].text = "Despertar" if pet.sleeping else "Dormir"
        # En el móvil ya hay barras grandes: la vista no repite las del panel
        self.images = sprites.frames(pet, self.reaction, bars=False)
        gif = sprites.to_gif(pet, self.reaction)
        if gif != self.sent:  # sólo se envía por Bluetooth si cambia el dibujo
            self.sent = gif
            self.display.show(gif)

    def save(self):
        try:
            self.pet.save(self.save_path)
            self.stamp = os.stat(self.save_path).st_mtime_ns
        except OSError:  # p. ej. almacenamiento lleno: el juego sigue
            Logger.exception("No se pudo guardar la partida")
        pet = self.pet
        state = (pet.mood, pet.stage, pet.sleeping, pet.poop, int(pet.age // 3600),
                 *(round(getattr(pet, attr)) for _, attr, _ in STATS))
        if state != self.widget_state:
            self.widget_state = state
            android_widget.refresh()

    def animate(self, _dt):
        self.frame = (self.frame + 1) % len(self.images)
        self.screen.show(self.images[self.frame])
        Clock.schedule_once(self.animate, sprites.frame_ms(self.pet, self.reaction) / 1000)

    def say(self, text):
        """Mensaje temporal debajo de la mascota."""
        if self.message_timer:
            self.message_timer.cancel()
        self.message.text = text
        self.message_timer = Clock.schedule_once(
            lambda _: setattr(self.message, "text", ""), MESSAGE_SECONDS)

    def act(self, action):
        self.sync()
        self.pet.update()
        text, reaction = self.pet.act(action)
        self.say(text)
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
        """Huevo nuevo. Si la mascota sigue viva, pide confirmación."""
        if not self.pet.alive:
            self.start_over()
            return
        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(12))
        box.add_widget(ui.Text(text=f"{self.pet.name} sigue con vida.\n"
                                    "¿Empezar de cero? Se perderá la partida."))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        popup = Popup(title="Nueva mascota", content=box, size_hint=(0.86, None),
                      height=dp(230))
        cancel = ui.RoundButton(text="Cancelar")
        cancel.bind(on_release=lambda _: popup.dismiss())
        accept = ui.RoundButton(text="Empezar", color_base=ui.RED)
        accept.bind(on_release=lambda _: (popup.dismiss(), self.start_over()))
        row.add_widget(cancel)
        row.add_widget(accept)
        box.add_widget(row)
        self.popup = popup
        popup.open()

    def start_over(self):
        self.pet = Pet.new()
        self.stamp = None  # la nueva sustituye a la guardada
        self.say("¡Un huevo nuevo! Eclosiona en un minuto.")
        self.react(None)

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
        self.refresh()
        self.display.connect()
        self.set_status("Buscando pantalla...", busy=True)

    def set_status(self, text, busy=False):
        busy = busy or self.display.busy
        self.status.text = text
        self.status.color = ui.GREEN if self.display.connected and not busy else ui.MUTED
        self.connect_button.disabled = busy
        self.connect_button.text = "Espera..." if busy else "Conectar"

    def on_pause(self):
        self.sync()
        self.save()
        return True

    def on_resume(self):
        self.refresh()
        self.display.check()

    def on_stop(self):
        self.sync()
        self.save()


async def main():
    app = TamagotchiApp()
    await app.async_run(async_lib="asyncio")
    await asyncio.wait_for(app.display.disconnect(), timeout=8)


if __name__ == "__main__":
    asyncio.run(main())
