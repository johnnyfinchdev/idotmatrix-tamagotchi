"""El widget: misma lógica que la app, recursos al día y manifiesto correcto."""
import random
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image

from tamagotchi import sprites
from tamagotchi.android_widget import take_action
from tamagotchi.pet import Pet
from tools import make_widget_res
from tools.p4a_hook import add_widget

ROOT = Path(__file__).parent.parent
ACTIONS = ("feed", "play", "clean", "toggle_sleep", "medicine")
FIELDS = ("hunger", "happiness", "energy", "hygiene", "health", "age")


def scenario(rng):
    pet = Pet.new(now=0)
    for name in FIELDS[:-1]:
        setattr(pet, name, float(rng.choice([0, 5, 29, 50, 96, 100, rng.randint(1, 100)])))
    pet.health = max(pet.health, 1.0)
    pet.age = float(rng.choice([0, 30, 100, 90000]))
    start = " ".join(repr(getattr(pet, n)) for n in FIELDS)
    ops, expected, now = [], [], 0
    for _ in range(30):
        if rng.random() < 0.4:
            now += rng.choice([1, 59, 60, 3600, 5 * 3600, 30 * 3600])
            ops.append(f"wait {now}")
            pet.update(now=now)
            reaction = None
        else:
            action = rng.choice(ACTIONS)
            ops.append(action)
            reaction = pet.act(action)[1]
        expected.append([*(getattr(pet, n) for n in FIELDS), pet.poop, pet.sleeping,
                         pet.sick, pet.alive, sprites.state_for(pet), reaction or "-"])
    return f"{start} {len(ops)} {' '.join(ops)}", expected


@pytest.mark.skipif(not shutil.which("javac"), reason="sin Java")
def test_java_rules_match_python(tmp_path):
    subprocess.run(["javac", "-encoding", "utf-8", "-d", str(tmp_path),
                    str(ROOT / "android/src/dev/johnnyfinch/widget/PetLogic.java"),
                    str(ROOT / "tests/java/Harness.java")], check=True)
    rng = random.Random(1)
    cases = [scenario(rng) for _ in range(500)]
    out = subprocess.run(["java", "-cp", str(tmp_path), "Harness"], check=True, text=True,
                         input="\n".join(c[0] for c in cases), capture_output=True,
                         encoding="utf-8").stdout.splitlines()
    expected = [row for c in cases for row in c[1]]
    assert len(out) == len(expected)
    for line, row in zip(out, expected):
        got = line.split()
        assert [float(v) for v in got[:6]] == pytest.approx(row[:6]), (line, row)
        assert got[6:] == [str(v).lower() if isinstance(v, bool) else v for v in row[6:]]


def test_generated_resources_are_up_to_date(tmp_path):
    make_widget_res.main(tmp_path)
    res = ROOT / "android/res"
    names = {p.relative_to(tmp_path) for p in tmp_path.rglob("*.*")}
    assert names == {p.relative_to(res) for p in res.rglob("*.*")}
    for name in names:
        if name.suffix == ".xml":
            ET.fromstring((res / name).read_bytes())
            assert (res / name).read_text("utf-8") == (tmp_path / name).read_text("utf-8")
        else:
            with Image.open(res / name) as a, Image.open(tmp_path / name) as b:
                assert a.tobytes() == b.tobytes(), name


def test_every_widget_view_used_in_java_exists():
    import re

    java = (ROOT / "android/src/dev/johnnyfinch/widget/PetWidget.java").read_text("utf-8")
    layout = (ROOT / "android/res/layout/pet_widget.xml").read_text("utf-8")
    used = set(re.findall(r"R\.id\.(\w+)", java))
    assert used <= set(re.findall(r"@\+id/(\w+)", layout))


def test_manifest_hook():
    manifest = "<manifest><application>\n    </application></manifest>"
    result = add_widget(manifest)
    ET.fromstring(result.replace("android:", ""))
    assert "PetWidget" in result and add_widget(result) == result


def test_widget_action_is_consumed_once():
    class Intent:
        extras = {"accion": "connect"}

        def getStringExtra(self, key):
            return self.extras.get(key)

        def removeExtra(self, key):
            self.extras.pop(key)

    intent = Intent()
    assert take_action(intent) == "connect"
    assert take_action(intent) is None
