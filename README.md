# Tamagotchi iDotMatrix

Mascota virtual para Android que se ve en el móvil y en una pantalla LED
iDotMatrix de 32x32 por Bluetooth LE. Hecha con Python y Kivy.

## Cómo se juega
- El huevo eclosiona en un minuto; la mascota es adulta a las 24 h.
- Botones: Comer, Jugar, Limpiar, Dormir, Medicina y Nueva (pide confirmación si sigue viva).
- Las animaciones son las de la mascota de
  [idotmatrix-web](https://github.com/johnnyfinchdev/idotmatrix-web) (GPL-3.0). El huevo,
  la lápida, la cruz de enfermo y la caca son propios de esta app.
- Barras de la pantalla LED: comida, ánimo, energía y salud.
- El tiempo también pasa con la app cerrada. Una noche no la mata; días de abandono sí.

## Widget
Mantén pulsada la pantalla de inicio → **Widgets** → **Tamagotchi iDotMatrix**.
Tiene la mascota animada, las barras y todos los botones, y comparte la partida con la app.

- Comer, Jugar, Limpiar, Dormir y Medicina funcionan sin abrir la app.
- **Conectar pantalla LED** abre la app: un widget no puede usar el Bluetooth de la app.
  La pantalla LED recibe los cambios hechos en el widget al volver a la app.
- **Nueva** abre la app para confirmar (si la mascota ha muerto, no hace falta).
- Sin tocarlo, se actualiza cada 30 minutos.

Las reglas están en `tamagotchi/pet.py` y en `android/src/.../PetLogic.java`;
`tests/test_widget.py` comprueba que coinciden. `android/res` se genera con
`python -m tools.make_widget_res`.

## Obtener el APK
En GitHub: **Actions → Tests y APK →** última ejecución **→ Artifacts → tamagotchi-apk**.
Descomprime, pasa el APK al móvil y permite instalar apps de origen desconocido.
Es un APK de depuración (Android 7 o superior).

En local (Linux): `pip install buildozer==1.5.0 cython==0.29.36 && buildozer android debug`

## Probar en el ordenador
    pip install -r requirements.txt pytest
    python main.py
    python -m pytest

## Conectar la pantalla
Activa Bluetooth (y la ubicación en Android 11 o anterior), cierra la app oficial
iDotMatrix y pulsa **Conectar**. Se usa la primera pantalla `IDM-*` encontrada.
La pantalla se actualiza mientras la app está abierta. Si se pierde la conexión,
la app reintenta una vez y, si no puede, pide pulsar **Conectar**.

## Créditos y licencia
Basado en el trabajo de [python3-idotmatrix-client](https://github.com/derkalle4/python3-idotmatrix-client)
y su librería [python3-idotmatrix-library](https://github.com/derkalle4/python3-idotmatrix-library),
de Kalle Minkner y colaboradores. El cliente es una herramienta de línea de comandos,
así que la app usa directamente la librería en la que se apoya (versión 0.0.9, la misma
que fija el cliente). En `idotmatrix/` van sólo los módulos necesarios, sin modificar
salvo `__init__.py`. Licencia GPL-3.0.
