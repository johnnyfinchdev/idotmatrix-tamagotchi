"""Conexión con la pantalla iDotMatrix mediante asyncio."""
from __future__ import annotations

import asyncio
import logging

from idotmatrix import Common, ConnectionManager, Gif
from idotmatrix.const import UUID_WRITE_DATA

log = logging.getLogger(__name__)

# Android negocia un MTU de 517, pero no deja escribir más de 512 bytes de golpe
MAX_WRITE = 512
# Sin límite, una respuesta que nunca llega dejaba la app bloqueada para siempre
CONNECT_TIMEOUT = 30
SEND_TIMEOUT = 20


def describe(error: BaseException) -> str:
    """Motivo de un fallo en palabras que se puedan leer en el móvil."""
    if isinstance(error, asyncio.TimeoutError):
        return "la pantalla no responde"
    if "not turned on" in str(error):
        return "activa el Bluetooth del móvil"
    return str(error) or type(error).__name__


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
        self.busy = False  # buscando o (re)conectando
        self.address: str | None = None  # última pantalla a la que se conectó
        self._pending: bytes | None = None
        self._last: bytes | None = None
        self._lock = asyncio.Lock()
        self._tasks: set[asyncio.Task] = set()
        self._connecting: asyncio.Task | None = None

    def _submit(self, coro) -> asyncio.Task:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    def connect(self) -> asyncio.Task:
        """Busca y conecta. Pulsar varias veces no encola más búsquedas."""
        if self._connecting is None or self._connecting.done():
            self._connecting = self._submit(self._connect())
        return self._connecting

    def show(self, gif: bytes) -> asyncio.Task:
        """Envía la animación. Si hay un envío en curso, sólo se guarda la última."""
        self._pending = self._last = gif
        return self._submit(self._flush())

    def check(self) -> asyncio.Task:
        """Reconecta si la pantalla se ha ido sin avisar, o al volver a la app."""
        return self._submit(self._check())

    async def _open(self, address: str) -> None:
        await ConnectionManager().connectByAddress(address)
        await Common().setBrightness(50)

    async def _connect(self) -> None:
        async with self._lock:
            self.connected, self.busy = False, True
            try:
                await self._drop()
                self.on_status("Buscando pantalla...")
                devices = await asyncio.wait_for(ConnectionManager().scan(), CONNECT_TIMEOUT)
                if not devices:
                    self.busy = False
                    self.on_status("No encuentro ninguna pantalla IDM-*. "
                                   "Comprueba que esté encendida y cerca.")
                    return
                await asyncio.wait_for(self._open(devices[0]), CONNECT_TIMEOUT)
                self.address = devices[0]
                self._pending = self._last  # la pantalla recibe el dibujo actual
                self.connected, self.busy = True, False
                self.on_status(f"Conectado a {self.address}")
            except Exception as error:  # los errores de BLE varían según el móvil
                log.exception("fallo al conectar")
                await self._drop()
                self.busy = False
                self.on_status(f"Error de Bluetooth: {describe(error)}")
        await self._flush()

    async def _send(self, gif: bytes) -> None:
        await asyncio.wait_for(send_gif(ConnectionManager().client, gif), SEND_TIMEOUT)

    async def _flush(self) -> None:
        async with self._lock:
            if not self.connected or self._pending is None:
                return
            gif, self._pending = self._pending, None
            try:
                await self._send(gif)
            except Exception as error:  # los errores de BLE varían según el móvil
                log.exception("fallo al enviar")
                await self._reconnect(gif, f"Error al enviar: {describe(error)}")

    async def _check(self) -> None:
        async with self._lock:
            client = ConnectionManager().client
            if self.address is None or (self.connected and client and client.is_connected):
                return
            await self._reconnect(self._last, "Se perdió la conexión")

    async def _reconnect(self, gif: bytes | None, reason: str) -> None:
        """Un reintento con la misma pantalla. Se llama con el cerrojo cogido."""
        self.connected, self.busy = False, True
        self.on_status("Reconectando...")
        try:
            # Hay que soltar la conexión o la pantalla no vuelve a anunciarse
            await self._drop()
            await asyncio.wait_for(self._open(self.address), CONNECT_TIMEOUT)
            if gif is not None:
                await self._send(gif)
            self.connected, self.busy = True, False
            self.on_status(f"Conectado a {self.address}")
        except Exception:
            log.exception("fallo al reconectar")
            await self._drop()
            self.busy = False
            self._pending = gif
            self.on_status(f"{reason}. Pulsa Conectar.")

    async def _drop(self) -> None:
        conn = ConnectionManager()
        client, conn.client = conn.client, None  # la librería no lo recrea solo
        if client is None:
            return
        try:
            # aunque figure como desconectado, hay que liberarlo
            await asyncio.wait_for(client.disconnect(), 5)
        except Exception:
            log.exception("fallo al desconectar")

    async def disconnect(self) -> None:
        async with self._lock:
            self.connected, self.address = False, None
            await self._drop()
