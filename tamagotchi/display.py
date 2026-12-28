"""Conexión con la pantalla iDotMatrix mediante asyncio."""
from __future__ import annotations

import asyncio
import logging

from idotmatrix import Common, ConnectionManager, Gif
from idotmatrix.const import UUID_WRITE_DATA

log = logging.getLogger(__name__)

# Android negocia un MTU de 517, pero no deja escribir más de 512 bytes de golpe
MAX_WRITE = 512


async def send_gif(client, gif: bytes) -> None:
    """Como `Gif.uploadUnprocessed`, limitando el trozo y sin ocultar errores."""
    char = client.services.get_characteristic(UUID_WRITE_DATA)
    size = min(char.max_write_without_response_size, MAX_WRITE)
    for block in Gif()._createPayloads(gif):
        for i in range(0, len(block), size):
            await client.write_gatt_char(UUID_WRITE_DATA, block[i:i + size], response=True)


def fix_android_client(client_class) -> None:
    """Arregla un fallo de bleak 0.22.3 en Android.

    `is_connected` usa `__callbacks`, que sólo se crea dentro de `connect()`,
    y la librería iDotMatrix lo consulta antes de conectar por primera vez.
    """
    client_class._BleakClientP4Android__callbacks = None


class Display:
    """Se ejecuta en el mismo bucle asyncio que Kivy, en el hilo principal."""

    def __init__(self, on_status) -> None:
        self.on_status = on_status
        self.connected = False
        self._pending: bytes | None = None
        self._lock = asyncio.Lock()
        self._tasks: set[asyncio.Task] = set()

    def _submit(self, coro) -> asyncio.Task:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    def connect(self):
        return self._submit(self._connect())

    def show(self, gif: bytes):
        """Envía la animación. Si hay un envío en curso, sólo se guarda la última."""
        self._pending = gif
        return self._submit(self._flush())

    async def _connect(self) -> None:
        async with self._lock:
            conn = ConnectionManager()
            try:
                self.connected = False
                await self._drop()
                self.on_status("Buscando pantalla...")
                devices = await conn.scan()
                if not devices:
                    self.on_status("No encuentro ninguna pantalla IDM-*")
                    return
                await conn.connectByAddress(devices[0])
                await Common().setBrightness(50)
                self.connected = True
                self.on_status(f"Conectado a {devices[0]}")
            except Exception as error:  # los errores de BLE varían según el móvil
                log.exception("fallo al conectar")
                self.connected = False
                self.on_status(f"Error de Bluetooth: {error}")
        await self._flush()

    async def _flush(self) -> None:
        async with self._lock:
            if not self.connected or self._pending is None:
                return
            gif, self._pending = self._pending, None
            try:
                await send_gif(ConnectionManager().client, gif)
            except Exception as error:  # los errores de BLE varían según el móvil
                log.exception("fallo al enviar")
                self.connected = False
                self._pending = gif
                # Hay que soltar la conexión o la pantalla no vuelve a anunciarse
                await self._drop()
                self.on_status(f"Error al enviar: {error}. Pulsa Conectar.")

    async def _drop(self) -> None:
        conn = ConnectionManager()
        client, conn.client = conn.client, None  # la librería no lo recrea solo
        if client is None:
            return
        try:
            await client.disconnect()  # aunque figure como desconectado
        except Exception:
            log.exception("fallo al desconectar")

    async def disconnect(self) -> None:
        async with self._lock:
            self.connected = False
            await self._drop()
