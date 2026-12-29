"""Pulsa los botones de la app real. Necesita una pantalla (en CI, xvfb)."""
import asyncio
import os
import sys

import pytest

if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
    pytest.skip("sin pantalla", allow_module_level=True)

os.environ.setdefault("KIVY_NO_ARGS", "1")

import main  # noqa: E402
from tamagotchi.pet import Pet  # noqa: E402


def test_every_button(tmp_path, monkeypatch):
    monkeypatch.setattr(main.TamagotchiApp, "user_data_dir", str(tmp_path))
    checks = []

    async def drive(app):
        while app.root is None:
            await asyncio.sleep(0.05)
        await asyncio.sleep(0.3)
        press = lambda button: button.dispatch("on_release")

        assert app.buttons["feed"].disabled  # es un huevo
        app.pet.age, app.pet.hunger, app.pet.energy = 100, 40, 50
        app.refresh()
        for action, reaction in (("feed", "comer"), ("play", "jugar"), ("clean", "banar")):
            press(app.buttons[action])
            assert app.reaction == reaction and app.message.text
        press(app.buttons["medicine"])
        assert app.reaction == "no"
        press(app.buttons["toggle_sleep"])
        assert app.pet.sleeping and app.buttons["toggle_sleep"].text == "Despertar"
        press(app.buttons["toggle_sleep"])
        assert not app.pet.sleeping
        assert app.rows["hunger"].number.text == str(round(app.pet.hunger))
        assert app.rows["hunger"].bar.height >= 18

        press(app.new_button)  # viva: pide confirmación y no borra nada aún
        assert app.pet.age >= 100
        app.popup.dismiss()
        app.pet.alive = False
        app.refresh()
        assert app.buttons["feed"].disabled
        press(app.new_button)
        assert app.pet.alive and app.pet.stage == "huevo"
        assert Pet.load(app.save_path).stage == "huevo"
        app.on_pause()
        app.on_resume()

        # El widget cambia la partida con la app en segundo plano: no se pisa
        other = Pet.load(app.save_path)
        other.name, other.age, other.hunger = "Widget", 500, 12
        other.save(app.save_path)
        app.on_pause()
        assert (app.pet.name, Pet.load(app.save_path).name) == ("Widget", "Widget")
        app.widget_action("new")  # viva: pide confirmación
        app.popup.dismiss()
        assert app.pet.name == "Widget"
        checks.append(True)

    async def run():
        app = main.TamagotchiApp()
        running = asyncio.create_task(app.async_run(async_lib="asyncio"))
        try:
            await asyncio.wait_for(drive(app), 20)
        finally:
            app.stop()
            await asyncio.wait_for(running, 10)

    asyncio.run(run())
    assert checks
