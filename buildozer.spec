[app]
title = School Help
package.name = schoolhelp
package.domain = in.barmer
source.dir = .
source.include_exts = py,kv,png,jpg,ttf,json
version = 1.0.0
requirements = python3,kivy,pillow,openpyxl,pyjnius
orientation = portrait
fullscreen = 0
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
[buildozer]
log_level = 2
warn_on_root = 1
android.gradle_dependencies = androidx.core:core:1.13.1
android.extra_manifest_xml = %(source.dir)s/extra_manifest.xml
android.add_resources = %(source.dir)s/res
