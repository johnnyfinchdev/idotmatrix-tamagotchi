"""Conexión con la pantalla iDotMatrix mediante asyncio."""
from __future__ import annotations

import asyncio
import logging

from idotmatrix import Common, ConnectionManager, Gif

log = logging.getLogger(__name__)


def fix_android_client(client_class) -> None:
    """Arregla un fallo de bleak 0.22.3 en Android.

    `is_connected` usa `__callbacks`, que sólo se crea dentro de `connect()`,
    y la librería iDotMatrix lo consulta antes de conectar por primera vez.
    """
    client_class._BleakClientP4Android__callbacks = None


class Display:
    """Se ejecuta en el mismo bucle asyncio que Kivy, en el hilo principal."""

    def __init__(self, gif_path: str, on_status) -> None:
        self.gif_path = gif_path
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
                self.on_status("Buscando pantalla...")
                devices = await conn.scan()
                if not devices:
                    self.on_status("No encuentro ninguna pantalla IDM-*")
                    return
                await self._drop()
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
            with open(self.gif_path, "wb") as fh:
                fh.write(gif)
            try:
                # La librería devuelve False en vez de lanzar la excepción
                ok = await Gif().uploadUnprocessed(self.gif_path) is not False
            except Exception:
                log.exception("fallo al enviar")
                ok = False
            if not ok or not ConnectionManager().client.is_connected:
                self.connected = False
                self._pending = gif
                self.on_status("Se perdió la conexión. Pulsa Conectar.")

    async def _drop(self) -> None:
        conn = ConnectionManager()
        try:
            await conn.disconnect()
        finally:
            conn.client = None  # la librería no lo recrea si cambia la dirección

    async def disconnect(self) -> None:
        async with self._lock:
            self.connected = False
            await self._drop()
