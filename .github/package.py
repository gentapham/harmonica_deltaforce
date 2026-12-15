# -*- coding: utf-8 -*-
"""Gom file .exe và thư mục songs vào AutoThoiKen-DeltaForce.zip (dùng trong GitHub Actions)."""

import os
import zipfile

NAME = "AutoThoiKen-DeltaForce"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

with zipfile.ZipFile(os.path.join(ROOT, NAME + ".zip"), "w", zipfile.ZIP_DEFLATED) as archive:
    archive.write(os.path.join(ROOT, NAME + ".exe"), NAME + "/" + NAME + ".exe")
    songs = os.path.join(ROOT, "songs")
    for song in sorted(os.listdir(songs)):
        archive.write(os.path.join(songs, song), NAME + "/songs/" + song)
print("ok")
