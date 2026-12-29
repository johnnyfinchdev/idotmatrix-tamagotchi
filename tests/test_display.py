"""Prueba el envío con un Bluetooth simulado."""
import asyncio

import idotmatrix.connectionManager as cm
import tamagotchi.display as display_module
from tamagotchi import sprites
from tamagotchi.display import Display
from tamagotchi.pet import Pet

ADDRESS = "AA:BB:CC:DD:EE:FF"


class FakeClient:
    written = bytearray()

    def __init__(self, address):
        self.is_connected = False
        char = type("C", (), {"max_write_without_response_size": 20})()
        self.services = type("S", (), {"get_characteristic": lambda *_: char})()

    async def connect(self):
        self.is_connected = True

    async def disconnect(self):
        self.is_connected = False

    async def write_gatt_char(self, _uuid, data, response=False):
        FakeClient.written.extend(data)


def test_connect_and_upload(monkeypatch):
    async def scan():
        await asyncio.sleep(0)
        return [ADDRESS]

    monkeypatch.setattr(cm, "BleakClient", FakeClient)
    monkeypatch.setattr(cm.ConnectionManager, "scan", staticmethod(scan))

    async def run():
        statuses = []
        display = Display(statuses.append)
        gif = sprites.to_gif(Pet.new(now=0))
        await display.show(gif)
        assert not FakeClient.written  # sin conexión no envía, pero lo recuerda
        await display.connect()
        assert statuses[-1] == f"Conectado a {ADDRESS}"
        assert bytes(FakeClient.written).endswith(gif)
        await display.disconnect()
        assert not display.connected

    asyncio.run(run())


def test_reconnects_once_and_never_hangs(monkeypatch):
    async def scan():
        return [ADDRESS]

    monkeypatch.setattr(cm, "BleakClient", FakeClient)
    monkeypatch.setattr(cm.ConnectionManager, "scan", staticmethod(scan))
    monkeypatch.setattr(display_module, "SEND_TIMEOUT", 0.05)
    monkeypatch.setattr(cm.ConnectionManager(), "client", None)

    async def run():
        statuses = []
        display = Display(statuses.append)
        gif = sprites.to_gif(Pet.new(now=0))
        display.show(gif)
        first = display.connect()
        assert display.connect() is first  # pulsar dos veces no busca dos veces
        await first
        assert display.connected

        # La pantalla se apaga sin avisar: se reconecta sola
        cm.ConnectionManager().client.is_connected = False
        await display.check()
        assert display.connected and cm.ConnectionManager().client.is_connected

        # Un envío que nunca contesta: se corta, reintenta y lo explica
        async def never(*_args, **_kwargs):
            await asyncio.sleep(10)

        monkeypatch.setattr(FakeClient, "write_gatt_char", never)
        monkeypatch.setattr(display_module.Common, "setBrightness", lambda *_: asyncio.sleep(0))
        await display.show(gif)
        assert not display.connected and not display.busy
        assert statuses[-2:] == ["Reconectando...",
                                 "Error al enviar: la pantalla no responde. Pulsa Conectar."]

    asyncio.run(asyncio.wait_for(run(), 5))
