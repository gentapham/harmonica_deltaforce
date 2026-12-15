#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đóng gói app.py thành AutoThoiKen-DeltaForce.exe (cần: pip install pyinstaller pillow)."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
NAME = "AutoThoiKen-DeltaForce"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", NAME, "--icon", os.path.join(ASSETS, "icon.ico"),
        "--distpath", HERE, "--workpath", os.path.join(HERE, "build"), "--specpath", os.path.join(HERE, "build"),
    ]
    for image in ("icon_64.png", "logo_80.png"):
        command += ["--add-data", os.path.join(ASSETS, image) + os.pathsep + "."]
    target = os.path.join(HERE, NAME + ".exe")
    old = os.path.join(HERE, NAME + ".old.exe")
    if os.path.exists(old):
        try:
            os.remove(old)
        except OSError:
            pass
    if os.path.exists(target):
        try:
            os.remove(target)
        except OSError:  # app đang mở: Windows cho đổi tên file đang chạy, nên dời nó sang .old
            os.replace(target, old)
            print("App đang mở: bản cũ được đổi tên thành %s.old.exe, đóng app rồi xóa nó đi." % NAME)
    subprocess.check_call(command + [os.path.join(HERE, "app.py")], cwd=HERE)
    print("Xong: %s.exe (để cùng chỗ với thư mục songs)" % NAME)


if __name__ == "__main__":
    main()
