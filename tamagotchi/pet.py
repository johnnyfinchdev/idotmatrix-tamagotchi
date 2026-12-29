"""Lógica de la mascota. Python puro: no sabe nada de Kivy ni de Bluetooth."""
from __future__ import annotations

import json
import math
import os
import time
from dataclasses import asdict, dataclass, fields

STEP = 60  # segundos por paso de simulación
MAX_CATCH_UP = 7 * 24 * 3600
HATCH_AGE = 60
ADULT_AGE = 24 * 3600

# Puntos (sobre 100) que cambian por hora
HUNGER_RATE = 10.0
HAPPINESS_RATE = 8.0
ENERGY_RATE = 7.0
HYGIENE_RATE = 5.0
POOP_HYGIENE_RATE = 15.0
SLEEP_RECOVERY = 25.0
SLEEP_SLOWDOWN = 0.3
POOP_EVERY = 3 * 3600


def clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


@dataclass
class Pet:
    name: str = "Pixel"
    hunger: float = 80.0  # 100 = saciado
    happiness: float = 80.0
    energy: float = 80.0
    hygiene: float = 100.0
    health: float = 100.0
    age: float = 0.0
    poop: bool = False
    poop_timer: float = 0.0
    sleeping: bool = False
    sick: bool = False
    alive: bool = True
    last_update: float = 0.0

    @classmethod
    def new(cls, name: str = "Pixel", now: float | None = None) -> "Pet":
        return cls(name=name, last_update=time.time() if now is None else now)

    @property
    def stage(self) -> str:
        if self.age < HATCH_AGE:
            return "huevo"
        return "bebé" if self.age < ADULT_AGE else "adulto"

    @property
    def mood(self) -> str:
        """Estado dominante, usado para elegir la animación."""
        if not self.alive:
            return "muerto"
        if self.stage == "huevo":
            return "huevo"
        if self.sleeping:
            return "dormido"
        if self.sick:
            return "enfermo"
        if self.hunger < 30:
            return "hambre"
        if self.hygiene < 30 or self.poop:
            return "sucio"
        if self.energy < 25:
            return "cansado"
        if self.happiness < 35:
            return "triste"
        return "feliz"

    def update(self, now: float | None = None) -> None:
        """Aplica el tiempo transcurrido, también con la app cerrada."""
        now = time.time() if now is None else now
        elapsed = min(max(0.0, now - self.last_update), MAX_CATCH_UP)
        self.last_update = now
        while elapsed > 0 and self.alive:
            step = min(STEP, elapsed)
            self._step(step)
            elapsed -= step

    def _step(self, seconds: float) -> None:
        self.age += seconds
        if self.age < HATCH_AGE:
            return
        hours = seconds / 3600
        slow = SLEEP_SLOWDOWN if self.sleeping else 1.0
        self.hunger = clamp(self.hunger - HUNGER_RATE * hours * slow)
        self.happiness = clamp(self.happiness - HAPPINESS_RATE * hours * slow)
        if self.sleeping:
            self.energy = clamp(self.energy + SLEEP_RECOVERY * hours)
            if self.energy >= 100:
                self.sleeping = False
        else:
            self.energy = clamp(self.energy - ENERGY_RATE * hours)
            self.poop_timer += seconds
            if self.poop_timer >= POOP_EVERY:
                self.poop = True
                self.poop_timer = 0.0
        dirt = POOP_HYGIENE_RATE if self.poop else HYGIENE_RATE
        self.hygiene = clamp(self.hygiene - dirt * hours * slow)

        neglected = sum(v <= 0 for v in (self.hunger, self.happiness, self.hygiene))
        if self.hygiene < 15 or self.hunger <= 0:
            self.sick = True
        damage = 6.0 * neglected + (3.0 if self.sick else 0.0)
        if damage:
            self.health = clamp(self.health - damage * hours)
        else:
            self.health = clamp(self.health + 2.0 * hours)
        if self.health <= 0:
            self.alive = False
            self.sleeping = False

    # --- Acciones: devuelven el mensaje que se enseña al jugador ---

    def _blocked(self) -> str | None:
        if not self.alive:
            return f"{self.name} ya no está. Empieza una mascota nueva."
        if self.stage == "huevo":
            return "El huevo aún no ha eclosionado."
        if self.sleeping:
            return f"Shhh... {self.name} está durmiendo."
        return None

    def feed(self) -> str:
        if msg := self._blocked():
            return msg
        if self.hunger >= 95:
            return f"{self.name} no tiene hambre."
        self.hunger = clamp(self.hunger + 30)
        return f"¡Ñam! {self.name} ha comido."

    def play(self) -> str:
        if msg := self._blocked():
            return msg
        if self.energy < 15:
            return f"{self.name} está demasiado cansado para jugar."
        self.happiness = clamp(self.happiness + 25)
        self.energy = clamp(self.energy - 10)
        self.hunger = clamp(self.hunger - 5)
        return f"¡{self.name} se lo ha pasado en grande!"

    def clean(self) -> str:
        if msg := self._blocked():
            return msg
        self.poop = False
        self.poop_timer = 0.0
        self.hygiene = 100.0
        return "Todo limpio."

    def medicine(self) -> str:
        if msg := self._blocked():
            return msg
        if not self.sick:
            return f"{self.name} no está enfermo."
        self.sick = False
        self.health = clamp(self.health + 30)
        return f"{self.name} se encuentra mejor."

    def toggle_sleep(self) -> str:
        if not self.alive or self.stage == "huevo":
            return self._blocked() or ""
        if not self.sleeping and self.energy >= 95:
            # antes "se dormía" y despertaba en el acto
            return f"{self.name} no tiene sueño."
        self.sleeping = not self.sleeping
        return f"{self.name} se ha dormido." if self.sleeping else f"{self.name} se ha despertado."

    def act(self, action: str) -> tuple[str, str | None]:
        """Hace una acción y dice qué animación de respuesta toca, si hay."""
        before = asdict(self)
        message = getattr(self, action)()
        if not self.alive or self.stage == "huevo":
            return message, None
        # Limpiar lo ya limpio también muestra el baño, salvo si está dormida
        if asdict(self) == before and (action != "clean" or self.sleeping):
            return message, "no"
        reactions = {"feed": "comer", "play": "jugar", "clean": "banar", "medicine": "feliz"}
        return message, reactions.get(action)

    # --- Guardado ---

    def save(self, path: str) -> None:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(asdict(self), fh)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path: str) -> "Pet":
        """Carga la partida; si no existe o está dañada, empieza una nueva."""
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            # Un dato con el tipo equivocado cerraba la app: se descarta
            default = cls()
            good = {}
            for f in fields(cls):
                value, expected = data.get(f.name), type(getattr(default, f.name))
                if expected is float and type(value) in (int, float) and math.isfinite(value):
                    good[f.name] = float(value)
                elif expected is not float and type(value) is expected:
                    good[f.name] = value
            good.setdefault("last_update", time.time())
            return cls(**good)
        except (OSError, ValueError, TypeError, AttributeError):
            return cls.new()
