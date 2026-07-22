[app]
title = Rekap Stok
package.name = rekapstok
package.domain = org.yanuar

source.dir = .
source.include_exts = py,kv,png,jpg,ttf

version = 3.0

requirements = python3,kivy,pillow

orientation = portrait
fullscreen = 0

icon.filename = %(source.dir)s/icon.png

android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

android.api = 33
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a,armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
