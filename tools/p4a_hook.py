"""python-for-android no permite declarar un widget: se añade al manifiesto generado."""
from pathlib import Path

RECEIVER = """
        <receiver android:name="dev.johnnyfinch.widget.PetWidget"
                  android:label="Tamagotchi" android:exported="false">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data android:name="android.appwidget.provider"
                       android:resource="@xml/pet_widget_info" />
        </receiver>
    </application>"""


def add_widget(manifest: str) -> str:
    if "dev.johnnyfinch.widget.PetWidget" in manifest:
        return manifest
    if "</application>" not in manifest:
        raise RuntimeError("AndroidManifest.xml sin </application>")
    return manifest.replace("</application>", RECEIVER.lstrip("\n"), 1)


def before_apk_assemble(toolchain):
    # p4a llama al gancho desde la carpeta de la distribución
    path = Path("src/main/AndroidManifest.xml")
    path.write_text(add_widget(path.read_text(encoding="utf-8")), encoding="utf-8")
    print("Widget añadido al manifiesto")
