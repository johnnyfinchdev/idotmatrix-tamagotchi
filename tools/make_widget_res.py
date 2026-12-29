"""Genera android/res (diseño y dibujos del widget). Ejecutar tras cambiar los sprites:

    python -m tools.make_widget_res
"""
import sys
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw

from tamagotchi import sprites, webpet

SCALE = 10  # Android suaviza al ampliar: se entregan ya ampliados sin suavizar
NS = 'xmlns:android="http://schemas.android.com/apk/res/android"'
STATS = (("hunger", "Comida", "#FFA531"), ("happiness", "Ánimo", "#FF5FA2"),
         ("energy", "Energía", "#35B8FF"), ("hygiene", "Higiene", "#2DD4BF"),
         ("health", "Salud", "#4CD47A"))
BUTTONS = ((("feed", "Comer", "orange"), ("play", "Jugar", "pink"), ("clean", "Limpiar", "teal")),
           (("toggle_sleep", "Dormir", "purple"), ("medicine", "Medicina", "red"),
            ("new_pet", "Nueva", "grey")))
COLORS = {"orange": "#D98C2A", "pink": "#D9518A", "teal": "#25B5A2", "purple": "#7669D2",
          "red": "#D94D51", "grey": "#323850", "blue": "#2D9CD9", "card": "#1B2030",
          "back": "#10131C", "screen": "#000000"}


def _big(img: Image.Image) -> Image.Image:
    return img.resize((32 * SCALE, 32 * SCALE), Image.NEAREST)


def images() -> dict:
    out = {}
    for f in range(sprites.FRAMES):
        for state in webpet.STATES:
            out[f"pet_{state}_{f}"] = _big(webpet.frame(state, f))
        for name, mood in (("egg", "huevo"), ("grave", "muerto")):
            out[f"pet_{name}_{f}"] = _big(sprites.draw_frame(SimpleNamespace(mood=mood), f))
    sick = Image.new("RGBA", (32, 32))
    d = ImageDraw.Draw(sick)
    d.rectangle((2, 11, 3, 16), fill=(255, 30, 30, 255))
    d.rectangle((0, 13, 5, 14), fill=(255, 30, 30, 255))
    poop = Image.new("RGBA", (32, 32))
    d = ImageDraw.Draw(poop)
    for box in ((26, 29, 31, 31), (27, 27, 30, 28), (28, 25, 29, 26)):
        d.rectangle(box, fill=(150, 90, 30, 255))
    out["pet_sick"], out["pet_poop"] = _big(sick), _big(poop)
    return out


def _shape(color: str, radius: int) -> str:
    return (f'<shape {NS} android:shape="rectangle">\n    <solid android:color="{color}"/>\n'
            f'    <corners android:radius="{radius}dp"/>\n</shape>\n')


def _progress(color: str) -> str:
    return f'''<layer-list {NS}>
    <item android:id="@android:id/background">
        <shape><solid android:color="#2B3146"/><corners android:radius="6dp"/></shape>
    </item>
    <item android:id="@android:id/progress">
        <clip><shape><solid android:color="{color}"/><corners android:radius="6dp"/></shape></clip>
    </item>
</layer-list>
'''


def _text(ident: str, extra: str, size: int = 12, color: str = "#F2F4FA") -> str:
    return (f'<TextView android:id="@+id/{ident}" android:textSize="{size}sp" '
            f'android:textColor="{color}" android:maxLines="1" android:gravity="center" {extra}/>')


def _stat(key: str, title: str) -> str:
    bar = ('<ProgressBar android:id="@+id/{}" style="?android:attr/progressBarStyleHorizontal"\n'
           '                    android:layout_width="match_parent" android:layout_height="12dp"\n'
           '                    android:max="100" android:progressDrawable="@drawable/{}"/>')
    return f'''        <LinearLayout android:layout_width="match_parent" android:layout_height="17dp"
            android:orientation="horizontal" android:gravity="center_vertical">
            <TextView android:layout_width="56dp" android:layout_height="wrap_content"
                android:text="{title}" android:textSize="11sp" android:textColor="#F2F4FA"/>
            <FrameLayout android:layout_width="0dp" android:layout_weight="1"
                android:layout_height="12dp">
                {bar.format("bar_" + key, "widget_bar_" + key)}
                {bar.format("low_" + key, "widget_bar_low")}
            </FrameLayout>
            <TextView android:id="@+id/num_{key}" android:layout_width="28dp"
                android:layout_height="wrap_content" android:gravity="end"
                android:textSize="11sp" android:textColor="#F2F4FA"/>
        </LinearLayout>'''


def _layout() -> str:
    image = ('<ImageView{} android:layout_width="match_parent" '
             'android:layout_height="match_parent" android:scaleType="fitCenter"{}/>')
    frames = "\n".join("            " + image.format(f' android:id="@+id/frame{f}"', "")
                       for f in range(sprites.FRAMES))
    overlays = "\n".join(
        "        " + image.format(f' android:id="@+id/{name}"',
                                  f' android:src="@drawable/pet_{name}" android:visibility="gone"')
        for name in ("sick", "poop"))
    rows = []
    for row in BUTTONS:
        cells = "\n".join(
            "        " + _text(ident, 'android:layout_width="0dp" android:layout_weight="1" '
                                     'android:layout_height="match_parent" android:layout_margin="2dp" '
                                     f'android:textStyle="bold" android:text="{title}" '
                                     f'android:background="@drawable/widget_{color}"')
            for ident, title, color in row)
        rows.append('    <LinearLayout android:layout_width="match_parent" '
                    'android:layout_height="38dp" android:orientation="horizontal">\n'
                    f'{cells}\n    </LinearLayout>')
    wide = 'android:layout_width="match_parent" android:layout_height="wrap_content"'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout {NS} android:layout_width="match_parent" android:layout_height="match_parent"
    android:orientation="vertical" android:padding="10dp" android:background="@drawable/widget_back">
    {_text("name", wide + ' android:textStyle="bold" android:text="Pixel"', 17)}
    {_text("mood", wide, 11, "#98A1BB")}
    <FrameLayout android:id="@+id/screen" android:layout_width="match_parent"
        android:layout_height="0dp" android:layout_weight="1" android:layout_marginTop="4dp"
        android:padding="4dp" android:background="@drawable/widget_screen">
        <ViewFlipper android:id="@+id/flipper" android:layout_width="match_parent"
            android:layout_height="match_parent" android:autoStart="true"
            android:flipInterval="400">
{frames}
        </ViewFlipper>
{overlays}
    </FrameLayout>
    {_text("message", wide)}
    <LinearLayout android:id="@+id/stats" {wide} android:orientation="vertical"
        android:paddingBottom="4dp">
{chr(10).join(_stat(key, title) for key, title, _ in STATS)}
    </LinearLayout>
{chr(10).join(rows)}
    {_text("connect", 'android:layout_width="match_parent" android:layout_height="34dp" '
                      'android:layout_marginTop="4dp" android:textStyle="bold" '
                      'android:text="Conectar pantalla LED" android:background="@drawable/widget_blue"')}
</LinearLayout>
'''


def xml_files() -> dict:
    out = {"layout/pet_widget.xml": _layout()}
    radius = {"back": 20, "screen": 14, "card": 14}
    for name, color in COLORS.items():
        out[f"drawable/widget_{name}.xml"] = _shape(color, radius.get(name, 11))
    for key, _, color in STATS:
        out[f"drawable/widget_bar_{key}.xml"] = _progress(color)
    out["drawable/widget_bar_low.xml"] = _progress("#FF5A5F")
    out["xml/pet_widget_info.xml"] = f'''<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider {NS}
    android:minWidth="250dp" android:minHeight="360dp"
    android:minResizeWidth="180dp" android:minResizeHeight="220dp"
    android:targetCellWidth="4" android:targetCellHeight="5"
    android:resizeMode="horizontal|vertical" android:widgetCategory="home_screen"
    android:updatePeriodMillis="1800000"
    android:previewImage="@drawable/pet_feliz_0"
    android:initialLayout="@layout/pet_widget"/>
'''
    return out


def main(root: Path) -> None:
    for path, text in xml_files().items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    (root / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
    for name, img in images().items():
        img.save(root / "drawable-nodpi" / f"{name}.png", optimize=True)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "android/res"))
