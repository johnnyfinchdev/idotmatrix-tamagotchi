"""Ejecuta el cliente Bluetooth de Android de bleak con un Java simulado."""
import asyncio
import sys
import types
from unittest.mock import MagicMock

import pytest

import idotmatrix.connectionManager as cm
from idotmatrix.const import UUID_WRITE_DATA
from tamagotchi import sprites
from tamagotchi.display import Display, fix_android_client
from tamagotchi.pet import Pet

ADDRESS = "AA:BB:CC:DD:EE:FF"
SERVICE_UUID = "000000fa-0000-1000-8000-00805f9b34fb"


class Java:
    """Lo que Android devolvería: servicio, característica y conexión GATT."""

    def __init__(self):
        self.written = bytearray()
        self.value = None
        self.callback = None
        self.characteristic = MagicMock()
        self.characteristic.getUuid().toString.return_value = UUID_WRITE_DATA
        self.characteristic.getInstanceId.return_value = 2
        self.characteristic.getProperties.return_value = 0
        self.characteristic.getDescriptors.return_value = []
        self.characteristic.setValue.side_effect = lambda data: setattr(self, "value", bytes(data))
        self.service = MagicMock()
        self.service.getUuid().toString.return_value = SERVICE_UUID
        self.service.getInstanceId.return_value = 1
        self.service.getCharacteristics.return_value = [self.characteristic]

    def connectGatt(self, _context, _auto, callback, _transport):
        self.callback = callback
        callback.onConnectionStateChange(0, 2)
        return self

    def requestMtu(self, _mtu):
        self.callback.onMtuChanged(517, 0)
        return True

    def discoverServices(self):
        self.callback.onServicesDiscovered(0)
        return True

    def getServices(self):
        return [self.service]

    def writeCharacteristic(self, _characteristic):
        if len(self.value) > 512:  # límite de Android para un atributo GATT
            raise ValueError("value should not be longer than 512")
        self.written.extend(self.value)
        self.callback.onCharacteristicWrite(2, 0)
        return True

    def disconnect(self):
        self.callback.onConnectionStateChange(0, 0)

    def close(self):
        pass


@pytest.fixture
def android(monkeypatch):
    java = Java()
    classes = {}

    def autoclass(name):
        cls = classes.setdefault(name, MagicMock(name=name))
        if name == "android.bluetooth.BluetoothAdapter":
            cls.STATE_ON = 12
            cls.getDefaultAdapter.return_value.getState.return_value = 12
            cls.getDefaultAdapter.return_value.getRemoteDevice.return_value = java
        elif name == "android.bluetooth.BluetoothProfile":
            cls.STATE_CONNECTED, cls.STATE_DISCONNECTED = 2, 0
        elif name == "android.bluetooth.BluetoothGatt":
            cls.GATT_SUCCESS = 0
        elif name == "android.bluetooth.le.ScanCallback":
            (cls.SCAN_FAILED_ALREADY_STARTED,
             cls.SCAN_FAILED_APPLICATION_REGISTRATION_FAILED,
             cls.SCAN_FAILED_FEATURE_UNSUPPORTED,
             cls.SCAN_FAILED_INTERNAL_ERROR) = 1, 2, 3, 4
        elif name.endswith("PythonBluetoothGattCallback"):
            return lambda python_callback: python_callback
        return cls

    jnius = types.ModuleType("jnius")
    jnius.autoclass = autoclass
    jnius.cast = lambda _type, obj: obj
    jnius.java_method = lambda _signature: lambda function: function
    jnius.PythonJavaClass = object
    broadcast = types.ModuleType("android.broadcast")
    broadcast.BroadcastReceiver = MagicMock()
    for name, module in (("jnius", jnius), ("android", types.ModuleType("android")),
                         ("android.broadcast", broadcast)):
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setenv("P4A_BOOTSTRAP", "sdl2")
    for name in [m for m in sys.modules if m.startswith("bleak.backends.p4android")]:
        monkeypatch.delitem(sys.modules, name)
    from bleak.backends.p4android.client import BleakClientP4Android

    monkeypatch.setattr(cm.ConnectionManager(), "client", None)
    return java, BleakClientP4Android


def test_bleak_fails_without_the_fix(android):
    """El error que salía en el móvil al pulsar Conectar."""
    client = cm.BleakClient(ADDRESS)
    with pytest.raises(AttributeError, match="_BleakClientP4Android__callbacks"):
        client.is_connected


def test_connect_send_and_reconnect(android, monkeypatch):
    java, client_class = android
    fix_android_client(client_class)

    async def scan():
        return [ADDRESS]

    monkeypatch.setattr(cm.ConnectionManager, "scan", staticmethod(scan))

    async def run():
        statuses = []
        display = Display(statuses.append)
        gif = sprites.to_gif(Pet.new(now=0))
        display.show(gif)
        for _ in range(2):  # conectar y volver a pulsar Conectar
            java.written.clear()
            display.show(gif)
            await display.connect()
            await display.show(gif)
            assert statuses[-1] == f"Conectado a {ADDRESS}"
            assert display.connected
            assert bytes(java.written).endswith(gif)
        # Un fallo al enviar suelta la conexión y enseña el motivo
        java.writeCharacteristic = lambda _c: False
        await display.show(gif)
        assert not display.connected and cm.ConnectionManager().client is None
        assert statuses[-1].startswith("Error al enviar: ")

    asyncio.run(asyncio.wait_for(run(), 10))
