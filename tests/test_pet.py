import io
import json
from pathlib import Path

import pytest
from PIL import Image

from tamagotchi import sprites, webpet
from tamagotchi.pet import HATCH_AGE, Pet

HOUR = 3600


def hatched():
    pet = Pet.new(now=0)
    pet.update(now=HATCH_AGE)
    return pet


def test_egg_hatches():
    pet = Pet.new(now=0)
    assert pet.stage == "huevo"
    assert "huevo" in pet.feed()
    pet.update(now=HATCH_AGE)
    assert pet.stage == "bebé"


def test_time_passes_and_feeding_helps():
    pet = hatched()
    pet.update(now=HATCH_AGE + 6 * HOUR)
    assert pet.alive and pet.hunger < 30 and pet.poop
    before = pet.hunger
    pet.feed()
    assert pet.hunger == before + 30


def test_overnight_is_survivable_but_long_neglect_is_not():
    pet = hatched()
    pet.update(now=HATCH_AGE + 10 * HOUR)
    assert pet.alive
    pet.update(now=HATCH_AGE + 72 * HOUR)
    assert not pet.alive and pet.mood == "muerto"
    assert "nueva" in pet.feed()


def test_sleep_recovers_energy_and_blocks_actions():
    pet = hatched()
    pet.energy = 20
    pet.toggle_sleep()
    assert "durmiendo" in pet.play()
    pet.update(now=HATCH_AGE + HOUR)
    assert pet.energy > 40


def test_medicine_only_when_sick():
    pet = hatched()
    assert "no está enfermo" in pet.medicine()
    pet.sick, pet.health = True, 40
    pet.medicine()
    assert not pet.sick and pet.health == 70


def test_clock_going_backwards_is_ignored():
    pet = hatched()
    age = pet.age
    pet.update(now=0)
    assert pet.age == age


def test_save_load_and_corrupt_file(tmp_path):
    path = str(tmp_path / "pet.json")
    pet = hatched()
    pet.save(path)
    assert Pet.load(path) == pet
    for bad in ("{", "[]", '{"nope": 1'):
        (tmp_path / "pet.json").write_text(bad)
        assert Pet.load(path).alive


def test_gif_is_32x32_and_animated():
    pet = hatched()
    for setup in ({}, {"sleeping": True}, {"sick": True, "poop": True}, {"alive": False}):
        for key, value in setup.items():
            setattr(pet, key, value)
        with Image.open(io.BytesIO(sprites.to_gif(pet))) as img:
            assert img.size == (32, 32)
            assert img.n_frames > 1


@pytest.mark.parametrize("state", webpet.STATES)
def test_frames_match_idotmatrix_web(state):
    original = json.loads((Path(__file__).parent / "frames_web.json").read_text())
    for f in range(4):
        assert webpet.frame(state, f).tobytes().hex() == original[state][f], f


def test_actions_pick_their_reaction():
    pet = hatched()
    assert pet.act("feed")[1] == "comer"
    pet.hunger = 100
    assert pet.act("feed")[1] == "no"
    assert pet.act("play")[1] == "jugar"
    assert pet.act("clean")[1] == "banar"
    assert pet.act("toggle_sleep")[1] is None
    assert pet.act("play")[1] == "no"
    assert pet.act("clean")[1] == "no"  # dormida no se baña


def test_rested_pet_does_not_fall_asleep():
    pet = hatched()
    pet.energy = 100
    assert "no tiene sueño" in pet.toggle_sleep() and not pet.sleeping


def test_wrong_types_in_save_do_not_break_the_game(tmp_path):
    path = tmp_path / "pet.json"
    path.write_text('{"name": 5, "hunger": "x", "energy": NaN, "age": 100, "poop": 1}')
    pet = Pet.load(str(path))
    assert (pet.name, pet.hunger, pet.energy, pet.age, pet.poop) == ("Pixel", 80, 80, 100, False)
    pet.update()
