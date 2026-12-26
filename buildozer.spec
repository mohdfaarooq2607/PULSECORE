[app]
title = PULSECORE
package.name = pulsecore
package.domain = org.studentprojects
source.dir = .
source.include_exts = py,json,kv,png,jpg,ico,atlas
icon.filename = %(source.dir)s/assets/icon.png
version = 1.1.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
p4a.bootstrap = sdl2
