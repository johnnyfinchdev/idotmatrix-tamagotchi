"""Puente entre la app y el widget (sólo hace algo en Android)."""
from __future__ import annotations

import logging

from kivy.utils import platform

log = logging.getLogger(__name__)
EXTRA = "accion"


def refresh() -> None:
    """Redibuja el widget tras un cambio en la mascota."""
    if platform != "android":
        return
    try:
        from jnius import autoclass

        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        autoclass("dev.johnnyfinch.widget.PetWidget").refresh(activity)
    except Exception:  # el widget nunca debe cerrar la app
        log.exception("no se pudo actualizar el widget")


def take_action(intent) -> str | None:
    """Acción pedida desde el widget. Se consume para no repetirla."""
    action = intent.getStringExtra(EXTRA) if intent is not None else None
    if action:
        intent.removeExtra(EXTRA)
    return action


def listen(callback, loop) -> None:
    """Llama a `callback(accion)` cuando el widget abre la app."""
    if platform != "android":
        return
    from android import activity as events
    from jnius import autoclass

    def deliver(intent):
        action = take_action(intent)
        if action:  # Android llama desde otro hilo
            loop.call_soon_threadsafe(callback, action)

    events.bind(on_new_intent=deliver)
    deliver(autoclass("org.kivy.android.PythonActivity").mActivity.getIntent())
