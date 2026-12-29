[app]
title = Tamagotchi iDotMatrix
package.name = idotmatrixtamagotchi
package.domain = dev.johnnyfinch
source.dir = .
source.include_exts = py
source.exclude_dirs = tests,p4a-recipes,.github,.buildozer,bin,.venv
version = 0.4.0
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/icon.png
android.presplash_color = #10131c
requirements = python3,kivy==2.3.0,pillow,pyjnius,bleak,async_timeout,typing_extensions
orientation = portrait
fullscreen = 0

android.permissions = BLUETOOTH,BLUETOOTH_ADMIN,BLUETOOTH_SCAN,BLUETOOTH_CONNECT,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION
android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.accept_sdk_license = True
p4a.branch = v2024.01.21
p4a.local_recipes = ./p4a-recipes

[buildozer]
log_level = 2
warn_on_root = 0
