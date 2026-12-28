"""Prueba el envío con un Bluetooth simulado."""
import asyncio

import idotmatrix.connectionManager as cm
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


def test_connect_and_upload(tmp_path, monkeypatch):
    async def scan():
        await asyncio.sleep(0)
        return [ADDRESS]

    monkeypatch.setattr(cm, "BleakClient", FakeClient)
    monkeypatch.setattr(cm.ConnectionManager, "scan", staticmethod(scan))

    async def run():
        statuses = []
        display = Display(str(tmp_path / "pet.gif"), statuses.append)
        gif = sprites.to_gif(Pet.new(now=0))
        await display.show(gif)
        assert not FakeClient.written  # sin conexión no envía, pero lo recuerda
        await display.connect()
        assert statuses[-1] == f"Conectado a {ADDRESS}"
        assert bytes(FakeClient.written).endswith(gif)
        await display.disconnect()
        assert not display.connected

    asyncio.run(run())
