#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auto Thổi Kèn - Delta Force. Giao diện cho harmonica.py — Siêu Nhân Hồng Luôn Giúp Bạn."""

import ctypes
import json
import math
import os
import struct
import sys
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

import harmonica as engine

APP_NAME = "Auto Thổi Kèn"
APP_GAME = "Delta Force"
SLOGAN = "Siêu Nhân Hồng Luôn Giúp Đỡ Bạn"

# Bảng màu neon hồng trên nền tối
BG = "#140A12"
CARD = "#1D1019"
CARD_EDGE = "#3B1D30"
FIELD = "#170C14"
RAISED = "#2A1722"
PINK = "#FF3EA5"
PINK_HOT = "#FF6BBB"
PINK_DIM = "#7A1F52"
PINK_GLOW = "#40122C"
TEXT = "#F6ECF2"
MUTED = "#A98C9C"
GREEN = "#3DDC97"
FONT = "Segoe UI"

DEFAULT_KEYS = {"start": [0x78, "F9"], "stop": [0x79, "F10"]}  # [mã phím Windows, tên hiển thị]
NOTE_KEY_CODES = {0x5A, 0x58, 0x43, 0x56, 0x42, 0x4E, 0x4D, 0xBC}  # Z X C V B N M , dành cho kèn
MODIFIER_CODES = {0x10, 0x11, 0x12, 0x14, 0x5B, 0x5C, 0x90, 0x91}  # Shift, Ctrl, Alt, Caps, Win, Num, Scroll
KEY_LABELS = {"Prior": "PageUp", "Next": "PageDown", "grave": "`", "space": "Space", "Return": "Enter",
              "BackSpace": "Backspace", "minus": "-", "equal": "=", "bracketleft": "[", "bracketright": "]",
              "semicolon": ";", "apostrophe": "'", "period": ".", "slash": "/", "backslash": "\\"}
CARD_SHIFT = 38  # hai khung dưới được đẩy xuống để chừa chỗ cho dòng thông báo
COUNTDOWN_SECONDS = 3
SMOOTH = 4  # vẽ hình to gấp 4 rồi thu nhỏ lại để mép không bị răng cưa
WIDTH, HEIGHT = 680, 490  # kích thước thiết kế, nhân theo độ phóng to màn hình

FROZEN = getattr(sys, "frozen", False)
BASE_DIR = os.path.dirname(sys.executable if FROZEN else os.path.abspath(__file__))
ASSET_DIR = getattr(sys, "_MEIPASS", os.path.join(BASE_DIR, "assets"))
SONG_DIR = os.path.join(BASE_DIR, "songs")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
ORDER_FILE = os.path.join(SONG_DIR, "_Thứ tự bài hát.ini")

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetForegroundWindow.restype = ctypes.c_void_p
user32.GetParent.restype = ctypes.c_void_p
user32.GetParent.argtypes = (ctypes.c_void_p,)
user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
user32.GetAsyncKeyState.restype = ctypes.c_short


def clock(seconds):
    return "%d:%02d" % (seconds // 60, seconds % 60)


def colorref(hex_color):
    """'#RRGGBB' -> COLORREF của Windows (0x00BBGGRR)."""
    red, green, blue = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return ctypes.c_int(red | green << 8 | blue << 16)


class App:
    def __init__(self, root):
        self.root = root
        self.scale = root.winfo_fpixels("1i") / 96.0
        self.songs = []        # tên file trong thư mục songs/
        self.rows = []
        self.image_cache = {}  # các hình đã vẽ, giữ lại để Tk không xóa mất
        self.shapes = {}       # id trên canvas -> thông số hình
        self.arc_step = None
        self.groups = []       # các track của bài đang chọn
        self.track_index = 0
        self.path = None
        self.warnings = []
        self.player = None
        self.finished = []     # lý do dừng, do luồng thổi gửi về
        self.duration = 0.0
        self.note_count = 0
        self.countdown = 0
        self.countdown_job = None
        self.start_was_down = self.stop_was_down = False
        self.speed = 1.0
        self.lead = 30
        self.loop = False
        self.keys = self.load_keys()
        self.binding = None    # đang chờ phím mới cho 'start' hoặc 'stop'

        self.build()
        self.refresh_songs()
        self.set_state("idle")
        self.show_ready()
        ctypes.windll.winmm.timeBeginPeriod(1)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(20, self.tick)

    # ------------------------------------------------------------ công cụ vẽ

    def s(self, value):
        return int(round(value * self.scale))

    def font(self, size, weight="normal", slant="roman"):
        return tkfont.Font(family=FONT, size=size, weight=weight, slant=slant)

    def render(self, width, height, paint):
        """Vẽ một hình mịn: paint(draw, u) vẽ trên khung to gấp SMOOTH lần, u là số pixel cho mỗi đơn vị."""
        big = Image.new("RGBA", (max(width, 1) * SMOOTH, max(height, 1) * SMOOTH), (0, 0, 0, 0))
        paint(ImageDraw.Draw(big), self.scale * SMOOTH)
        return ImageTk.PhotoImage(big.resize((max(width, 1), max(height, 1)), Image.LANCZOS))

    def shape_image(self, spec):
        key = tuple(sorted(spec.items()))
        if key not in self.image_cache:
            fill, outline = spec["fill"] or None, spec["outline"] or None

            def paint(draw, u):
                box = [0, 0, spec["w"] * SMOOTH - 1, spec["h"] * SMOOTH - 1]
                line = max(int(round(spec["width"] * u)), SMOOTH) if outline else 0
                if spec["kind"] == "circle":
                    draw.ellipse(box, fill=fill, outline=outline, width=line)
                else:
                    draw.rounded_rectangle(box, radius=spec["radius"] * u, fill=fill, outline=outline, width=line)

            self.image_cache[key] = self.render(spec["w"], spec["h"], paint)
        return self.image_cache[key]

    def rounded(self, x0, y0, x1, y1, radius, fill="", outline="", width=1, tags=()):
        """Hình chữ nhật bo góc, mép mịn. Đổi màu sau này bằng self.paint(item, fill=...)."""
        spec = {"kind": "rect", "w": self.s(x1) - self.s(x0), "h": self.s(y1) - self.s(y0),
                "radius": min(radius * 0.62, (y1 - y0) / 2.0), "fill": fill, "outline": outline, "width": width}
        item = self.canvas.create_image(self.s(x0), self.s(y0), anchor="nw", image=self.shape_image(spec), tags=tags)
        self.shapes[item] = spec
        return item

    def circle(self, cx, cy, radius, fill="", outline="", width=1, tags=()):
        """Hình tròn mép mịn, đặt theo tâm."""
        size = self.s(radius * 2)
        spec = {"kind": "circle", "w": size, "h": size, "radius": 0, "fill": fill, "outline": outline, "width": width}
        item = self.canvas.create_image(self.s(cx), self.s(cy), image=self.shape_image(spec), tags=tags)
        self.shapes[item] = spec
        return item

    def paint(self, item, **changes):
        self.shapes[item].update(changes)
        self.canvas.itemconfigure(item, image=self.shape_image(self.shapes[item]))

    def glyph(self, name, size, color):
        """Icon tự vẽ: play, stop, gear."""
        key = ("icon", name, size, color)
        if key not in self.image_cache:
            pixels = self.s(size)

            def paint(draw, u):
                full = pixels * SMOOTH
                mid = full / 2.0
                if name == "play":
                    points = [(full * 0.24, full * 0.12), (full * 0.24, full * 0.88), (full * 0.90, mid)]
                    draw.polygon(points, fill=color)
                    draw.line(points + points[:2], fill=color, width=int(full * 0.10), joint="curve")
                elif name == "stop":
                    draw.rounded_rectangle([full * 0.16, full * 0.16, full * 0.84, full * 0.84], radius=full * 0.14,
                                           fill=color)
                else:  # bánh răng 8 răng
                    for tooth in range(8):
                        angle = math.radians(tooth * 45)
                        along, across = (math.cos(angle), math.sin(angle)), (-math.sin(angle), math.cos(angle))
                        corners = [(mid + along[0] * full * d + across[0] * full * w,
                                    mid + along[1] * full * d + across[1] * full * w)
                                   for d, w in ((0.28, -0.11), (0.47, -0.075), (0.47, 0.075), (0.28, 0.11))]
                        draw.polygon(corners, fill=color)
                    draw.ellipse([mid - full * 0.35, mid - full * 0.35, mid + full * 0.35, mid + full * 0.35], fill=color)
                    draw.ellipse([mid - full * 0.15, mid - full * 0.15, mid + full * 0.15, mid + full * 0.15],
                                 fill=(0, 0, 0, 0))

            self.image_cache[key] = self.render(pixels, pixels, paint)
        return self.image_cache[key]

    def text(self, x, y, content, size=10, color=TEXT, weight="normal", anchor="w", slant="roman", **options):
        return self.canvas.create_text(self.s(x), self.s(y), text=content, fill=color, anchor=anchor,
                                       font=self.font(size, weight, slant), **options)

    def card(self, x0, y0, x1, y1, title=None):
        self.rounded(x0, y0, x1, y1, 16, fill=CARD, outline=CARD_EDGE, width=1)
        if title:
            self.text(x0 + 16, y0 + 18, title, size=9, color=PINK, weight="bold")

    def button(self, x0, y0, x1, y1, label, command, primary=False, size=9):
        """Nút bo tròn vẽ trên canvas. Trả về id của chữ để đổi nhãn sau này."""
        fill, hover = (PINK, PINK_HOT) if primary else (RAISED, CARD_EDGE)
        tag = "btn%d" % len(self.canvas.find_all())
        shape = self.rounded(x0, y0, x1, y1, min(12, (y1 - y0) / 2), fill=fill,
                             outline=PINK if primary else CARD_EDGE, width=1, tags=tag)
        label_id = self.text((x0 + x1) / 2, (y0 + y1) / 2, label, size=size, weight="bold", anchor="center",
                             color=TEXT, tags=tag)
        self.canvas.tag_bind(tag, "<Enter>", lambda _e: self.paint(shape, fill=hover))
        self.canvas.tag_bind(tag, "<Leave>", lambda _e: self.paint(shape, fill=fill))
        self.canvas.tag_bind(tag, "<Button-1>", lambda _e: command())
        self.hand_cursor(tag)
        return label_id

    def hand_cursor(self, tag):
        self.canvas.tag_bind(tag, "<Enter>", lambda _e: self.canvas.configure(cursor="hand2"), add="+")
        self.canvas.tag_bind(tag, "<Leave>", lambda _e: self.canvas.configure(cursor=""), add="+")

    # ------------------------------------------------------------ giao diện

    def build(self):
        root = self.root
        root.title("%s - %s" % (APP_NAME, APP_GAME))
        root.configure(bg=BG)
        self.is_admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
        root.geometry("%dx%d" % (self.s(WIDTH), self.s(HEIGHT if self.is_admin else HEIGHT + 18)))
        root.resizable(False, False)
        try:
            self.icon = tk.PhotoImage(file=os.path.join(ASSET_DIR, "icon_64.png"))
            root.iconphoto(True, self.icon)
        except tk.TclError:
            self.icon = None
        self.style_title_bar()

        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)

        self.build_header()
        header_items = set(self.canvas.find_all())
        self.build_song_card()
        self.build_control_card()
        for item in set(self.canvas.find_all()) - header_items:
            self.canvas.move(item, 0, self.s(CARD_SHIFT))
        self.draw_speed()
        self.draw_toggle()
        self.root.bind("<KeyPress>", self.key_pressed)

        self.rounded(14, 96, 666, 128, 12, fill=CARD, outline=PINK_DIM, width=1)
        self.message_id = self.text(WIDTH / 2, 112, "", size=11, color=PINK_HOT, weight="bold", anchor="center")
        if not self.is_admin:
            link = self.text(662, 494, "Game không nhận phím? Mở bằng quyền Admin", size=8, color=PINK,
                             anchor="e", tags="admin")
            self.canvas.tag_bind("admin", "<Button-1>", lambda _e: self.restart_as_admin())
            self.canvas.itemconfigure(link, font=tkfont.Font(family=FONT, size=8, underline=True))
            self.hand_cursor("admin")

    def style_title_bar(self):
        """Thanh tiêu đề tối, viền hồng (Windows 11; bản cũ hơn thì bỏ qua)."""
        self.root.update_idletasks()
        window = user32.GetParent(self.root.winfo_id())
        dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
        for attribute, value in ((20, ctypes.c_int(1)), (35, colorref(BG)), (34, colorref(PINK)),
                                 (36, colorref(TEXT))):
            dwm(ctypes.c_void_p(window), attribute, ctypes.byref(value), ctypes.sizeof(value))

    def build_header(self):
        self.rounded(14, 12, 666, 88, 18, fill=CARD, outline=PINK_DIM, width=1)
        for radius, color in ((31, PINK_GLOW), (28, PINK_DIM), (26, PINK)):  # vòng sáng quanh logo
            self.circle(52, 50, radius, fill=RAISED, outline=color, width=2)
        try:
            logo = Image.open(os.path.join(ASSET_DIR, "logo_80.png")).convert("RGBA")
            ratio = self.scale / 2.0
            logo = logo.resize((max(int(logo.width * ratio), 1), max(int(logo.height * ratio), 1)), Image.LANCZOS)
            self.logo = ImageTk.PhotoImage(logo)
            self.canvas.create_image(self.s(52), self.s(50), image=self.logo)
        except (OSError, tk.TclError):
            self.text(52, 50, "♥", size=18, color=PINK, anchor="center")

        title_font = self.font(16, "bold")
        self.canvas.create_text(self.s(94), self.s(40), text=APP_NAME, fill=TEXT, anchor="w", font=title_font)
        offset = title_font.measure(APP_NAME + " ")
        self.canvas.create_text(self.s(94) + offset, self.s(40), text="- " + APP_GAME, fill=PINK, anchor="w",
                                font=title_font)
        self.text(95, 65, SLOGAN, size=9, color=MUTED, slant="italic")

        self.rounded(532, 34, 652, 66, 16, fill=RAISED, outline=CARD_EDGE, width=1)
        self.state_dot = self.circle(551, 50, 5, fill=MUTED)
        self.state_id = self.text(564, 50, "", size=9, weight="bold")

    def build_song_card(self):
        self.card(14, 98, 396, 440, "BÀI HÁT")
        self.count_id = self.text(380, 116, "", size=8, color=MUTED, anchor="e")
        self.rounded(26, 132, 384, 396, 10, fill=FIELD, outline=CARD_EDGE, width=1)
        self.listbox = tk.Listbox(
            self.canvas, activestyle="none", exportselection=False, bd=0, highlightthickness=0, bg=FIELD, fg=TEXT,
            selectbackground=PINK, selectforeground="#FFFFFF", font=self.font(10), relief="flat",
            yscrollcommand=self.draw_scroll_thumb)
        self.canvas.create_window(self.s(32), self.s(138), window=self.listbox, anchor="nw",
                                  width=self.s(340), height=self.s(252))
        self.listbox.bind("<<ListboxSelect>>", lambda _e: self.select_song())
        self.thumb = self.canvas.create_rectangle(0, 0, 0, 0, fill=PINK_DIM, outline="")
        self.button(26, 404, 132, 430, "Mở thư mục", self.open_folder)
        self.button(140, 404, 222, 430, "Làm mới", self.refresh_songs)

    def draw_scroll_thumb(self, first, last):
        first, last = float(first), float(last)
        if last - first >= 1.0:
            self.canvas.coords(self.thumb, 0, 0, 0, 0)
            return
        top, bottom = 138 + CARD_SHIFT, 390 + CARD_SHIFT
        self.canvas.coords(self.thumb, self.s(376), self.s(top + (bottom - top) * first),
                           self.s(380), self.s(top + (bottom - top) * last))

    def build_control_card(self):
        self.card(406, 98, 666, 440, "ĐIỀU KHIỂN")
        cx, cy = 536, 186

        # Nút tròn thổi/dừng, có vòng tiến độ bao quanh
        for radius, color in ((58, PINK_GLOW), (55, CARD_EDGE)):
            self.circle(cx, cy, radius, outline=color, width=4)
        self.arc = self.canvas.create_image(self.s(cx), self.s(cy))
        self.power = self.circle(cx, cy, 43, fill=RAISED, outline=PINK_DIM, width=2, tags="power")
        self.power_icon = self.canvas.create_image(self.s(cx + 1), self.s(cy - 9), image=self.glyph("play", 22, PINK),
                                                   tags="power")
        self.power_label = self.text(cx, cy + 19, "THỔI", size=9, weight="bold", anchor="center", tags="power")
        self.canvas.tag_bind("power", "<Enter>", lambda _e: self.paint(self.power, fill=CARD_EDGE))
        self.canvas.tag_bind("power", "<Leave>", lambda _e: self.paint(self.power, fill=RAISED))
        self.canvas.tag_bind("power", "<Button-1>", lambda _e: self.play_clicked())
        self.hand_cursor("power")

        self.name_id = self.text(cx, 256, "Chưa chọn bài", size=10, weight="bold", anchor="center")
        self.detail_id = self.text(cx, 274, "", size=8, color=MUTED, anchor="center")

        # Tốc độ: thanh trượt tự vẽ
        self.text(422, 298, "Tốc độ", size=9, color=MUTED)
        self.slider = (492, 610)
        self.canvas.create_line(self.s(self.slider[0]), self.s(298), self.s(self.slider[1]), self.s(298),
                                fill=CARD_EDGE, width=self.s(4), capstyle="round", tags="speed")
        self.speed_fill = self.canvas.create_line(0, 0, 0, 0, fill=PINK, width=self.s(4), capstyle="round",
                                                  tags="speed")
        self.speed_knob = self.circle(0, 0, 7, fill=TEXT, outline=PINK, width=2, tags="speed")
        self.speed_id = self.text(652, 298, "", size=9, color=PINK, weight="bold", anchor="e")
        self.canvas.tag_bind("speed", "<Button-1>", self.drag_speed)
        self.canvas.tag_bind("speed", "<B1-Motion>", self.drag_speed)
        self.hand_cursor("speed")
        self.draw_speed()

        # Trễ chuột: nút − / +
        self.text(422, 326, "Trễ chuột", size=9, color=MUTED)
        self.button(574, 315, 596, 337, "−", lambda: self.change_lead(-10), size=10)
        self.button(630, 315, 652, 337, "+", lambda: self.change_lead(10), size=10)
        self.lead_id = self.text(613, 326, "", size=9, weight="bold", anchor="center")
        self.change_lead(0)

        # Lặp lại: công tắc
        self.text(422, 354, "Lặp lại bài", size=9, color=MUTED)
        self.toggle_track = self.rounded(612, 344, 652, 364, 10, fill=RAISED, outline=CARD_EDGE, tags="loop")
        self.toggle_knob = self.circle(0, 0, 7, fill=MUTED, tags="loop")
        self.canvas.tag_bind("loop", "<Button-1>", lambda _e: self.toggle_loop())
        self.hand_cursor("loop")
        self.draw_toggle()

        # Track: chỉ hiện với file MIDI nhiều track
        self.track_label = self.text(422, 382, "Track", size=9, color=MUTED, state="hidden")
        self.track_id = self.text(613, 382, "", size=9, weight="bold", anchor="center", state="hidden")
        self.canvas.addtag_withtag("trackrow", self.track_label)
        self.canvas.addtag_withtag("trackrow", self.track_id)
        before = set(self.canvas.find_all())
        self.button(574, 371, 596, 393, "‹", lambda: self.change_track(-1), size=10)
        self.button(630, 371, 652, 393, "›", lambda: self.change_track(1), size=10)
        for item in set(self.canvas.find_all()) - before:
            self.canvas.addtag_withtag("trackrow", item)
            self.canvas.itemconfigure(item, state="hidden")

        # Hai nút phím tắt, bấm bằng chuột cũng được
        self.start_button = self.button(420, 404, 520, 430, "", self.start_clicked, primary=True)
        self.stop_button = self.button(526, 404, 620, 430, "", lambda: self.stop("đã dừng"))
        gear = self.button(626, 404, 652, 430, "", self.begin_binding)
        self.canvas.create_image(self.s(639), self.s(417), image=self.glyph("gear", 16, TEXT),
                                 tags=self.canvas.gettags(gear))
        self.draw_key_labels()

    # ------------------------------------------------------------ các điều khiển nhỏ

    def draw_speed(self):
        left, right = self.slider
        x = left + (self.speed - 0.5) * (right - left)
        y = 298 + CARD_SHIFT
        self.canvas.coords(self.speed_fill, self.s(left), self.s(y), self.s(x), self.s(y))
        self.canvas.coords(self.speed_knob, self.s(x), self.s(y))
        self.canvas.itemconfigure(self.speed_id, text="x%.2f" % self.speed)

    def drag_speed(self, event):
        left, right = self.s(self.slider[0]), self.s(self.slider[1])
        ratio = min(max((event.x - left) / (right - left), 0.0), 1.0)
        self.speed = round((0.5 + ratio) * 20) / 20.0  # bước 0.05
        self.draw_speed()
        if not self.playing:
            self.describe_song()

    def change_lead(self, delta):
        self.lead = min(max(self.lead + delta, 10), 150)
        self.canvas.itemconfigure(self.lead_id, text="%d" % self.lead)

    def toggle_loop(self):
        self.loop = not self.loop
        self.draw_toggle()

    def draw_toggle(self):
        x = 642 if self.loop else 622
        self.canvas.coords(self.toggle_knob, self.s(x), self.s(354 + CARD_SHIFT))
        self.paint(self.toggle_knob, fill=TEXT if self.loop else MUTED)
        self.paint(self.toggle_track, fill=PINK if self.loop else RAISED)

    def change_track(self, delta):
        if len(self.groups) > 1:
            self.track_index = (self.track_index + delta) % len(self.groups)
            self.describe_song()

    # ------------------------------------------------------------ phím tắt

    def load_keys(self):
        keys = {name: list(value) for name, value in DEFAULT_KEYS.items()}
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as handle:
                saved = json.load(handle).get("keys", {})
            for name in keys:
                code, label = saved[name]
                keys[name] = [int(code), str(label)]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return keys

    def save_keys(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as handle:
                json.dump({"keys": self.keys}, handle, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def draw_key_labels(self):
        self.canvas.itemconfigure(self.start_button, text="%s  ·  Thổi" % self.keys["start"][1])
        self.canvas.itemconfigure(self.stop_button, text="%s  ·  Dừng" % self.keys["stop"][1])

    def begin_binding(self):
        if self.playing or self.countdown_job:
            return
        self.binding = "start"
        self.root.focus_force()
        self.set_message("Bấm phím mới cho THỔI  (Esc để hủy)")

    def key_pressed(self, event):
        """Đang đổi phím: nhận phím vừa bấm làm phím tắt mới."""
        if not self.binding or event.keycode in MODIFIER_CODES:
            return
        if event.keysym == "Escape":
            self.keys = self.load_keys()
            self.binding = None
            self.draw_key_labels()
            self.show_ready()
            return
        action = "THỔI" if self.binding == "start" else "DỪNG"
        if event.keycode in NOTE_KEY_CODES:
            self.set_message("Phím này dùng để thổi nốt. Bấm phím khác cho %s  (Esc để hủy)" % action)
            return
        if self.binding == "stop" and event.keycode == self.keys["start"][0]:
            self.set_message("Phím này đã dùng cho THỔI. Bấm phím khác cho DỪNG  (Esc để hủy)")
            return
        label = KEY_LABELS.get(event.keysym, event.keysym.upper() if len(event.keysym) == 1 else event.keysym)
        self.keys[self.binding] = [event.keycode, label]
        self.draw_key_labels()
        if self.binding == "start":
            self.binding = "stop"
            self.set_message("Bấm phím mới cho DỪNG  (Esc để hủy)")
        else:
            self.binding = None
            self.save_keys()
            self.start_was_down = self.stop_was_down = True  # phím vừa bấm chưa nhả, đừng kích hoạt ngay
            self.show_ready()

    def show_ready(self):
        if self.songs:
            self.set_message("Vào game, mở kèn lên rồi bấm %s để thổi" % self.keys["start"][1])
        else:
            self.set_message("Chưa có bài nào. Chép bài vào thư mục bài hát rồi bấm Làm mới")

    def set_message(self, content):
        self.canvas.itemconfigure(self.message_id, text=content)

    def set_state(self, state):
        label, color = {"idle": ("Chưa thổi", MUTED), "count": ("Đếm ngược", PINK),
                        "play": ("Đang thổi", GREEN)}[state]
        self.canvas.itemconfigure(self.state_id, text=label)
        self.paint(self.state_dot, fill=color)
        playing = state != "idle"
        self.canvas.itemconfigure(self.power_icon, image=self.glyph("stop" if playing else "play", 22, PINK))
        self.canvas.itemconfigure(self.power_label, text="DỪNG" if playing else "THỔI")
        self.paint(self.power, outline=PINK if playing else PINK_DIM)

    def set_progress(self, fraction):
        step = int(round(min(max(fraction, 0.0), 1.0) * 360))
        if step == self.arc_step:
            return
        self.arc_step = step
        size = self.s(110)

        def paint(draw, u):
            if step:
                edge = size * SMOOTH - 1
                draw.arc([0, 0, edge, edge], start=-90, end=-90 + step, fill=PINK, width=int(round(4 * u)))

        self.arc_image = self.render(size, size, paint)
        self.canvas.itemconfigure(self.arc, image=self.arc_image)

    # ------------------------------------------------------------ bài hát

    def read_order(self):
        """Đọc file thứ tự: trả về danh sách (tên nhóm, [tên bài viết thường])."""
        sections = []
        try:
            with open(ORDER_FILE, encoding="utf-8-sig") as handle:
                for line in handle:
                    line = line.strip()
                    if not line or line.startswith(";"):
                        continue
                    if line.startswith("[") and line.endswith("]"):
                        sections.append((line[1:-1].strip(), []))
                    else:
                        if not sections:
                            sections.append(("", []))
                        sections[-1][1].append(line.lower())
        except (OSError, UnicodeError):
            pass
        return sections

    def refresh_songs(self):
        os.makedirs(SONG_DIR, exist_ok=True)
        selected = os.path.basename(self.path) if self.path else None
        files = sorted((f for f in os.listdir(SONG_DIR)
                        if f.lower().endswith(engine.SONG_EXTENSIONS) and not f.startswith("_")), key=str.lower)
        by_name = {}
        for name in files:
            by_name.setdefault(os.path.splitext(name)[0].lower(), name)
        self.rows = []  # mỗi dòng trong danh sách: tên file, hoặc None nếu là tên nhóm
        self.listbox.delete(0, "end")
        used = set()
        sections = self.read_order()
        grouped = [(title, [by_name[n] for n in wanted if n in by_name]) for title, wanted in sections]
        for _, found in grouped:
            used.update(found)
        rest = [name for name in files if name not in used]
        if rest:
            grouped.append(("Bài mới thêm" if sections else "", rest))
        for title, found in grouped:
            if not found:
                continue
            if title:
                self.listbox.insert("end", " " + title.upper())
                self.listbox.itemconfigure("end", foreground=PINK, selectforeground=PINK, selectbackground=FIELD)
                self.rows.append(None)
            for name in found:
                self.listbox.insert("end", "   " + os.path.splitext(name)[0])
                self.rows.append(name)
        self.songs = [name for name in self.rows if name]
        self.canvas.itemconfigure(self.count_id, text="%d bài" % len(self.songs))
        if selected in self.songs:
            self.listbox.selection_set(self.rows.index(selected))
        elif self.songs:  # mặc định chọn bài đầu tiên
            self.listbox.selection_set(self.rows.index(self.songs[0]))
            self.select_song()
        else:
            self.path, self.groups = None, []
            self.canvas.itemconfigure(self.name_id, text="Chưa có bài nào")
            self.canvas.itemconfigure(self.detail_id, text="Chép bài vào thư mục bài hát")

    def open_folder(self):
        os.makedirs(SONG_DIR, exist_ok=True)
        os.startfile(SONG_DIR)

    def select_song(self):
        picked = self.listbox.curselection()
        if not picked or self.playing:
            return
        row = picked[0]
        if self.rows[row] is None:  # bấm vào tên nhóm: chọn bài đầu của nhóm đó
            row += 1
            self.listbox.selection_clear(0, "end")
            if row >= len(self.rows) or self.rows[row] is None:
                return
            self.listbox.selection_set(row)
        path = os.path.join(SONG_DIR, self.rows[row])
        try:
            groups, warnings = engine.load_tracks(path)
            if not groups:
                raise ValueError("file không có nốt nhạc nào")
        except (OSError, ValueError, struct.error, IndexError) as error:
            self.path, self.groups = None, []
            self.canvas.itemconfigure(self.name_id, text="Không đọc được bài này")
            self.canvas.itemconfigure(self.detail_id, text=str(error)[:44])
            return
        self.path, self.groups, self.warnings = path, groups, warnings
        self.track_index = groups.index(engine.pick_melody(groups))
        self.canvas.itemconfigure("trackrow", state="normal" if len(groups) > 1 else "hidden")
        self.set_progress(0)
        self.describe_song()

    def current_song(self):
        """Lập lịch bấm cho bài đang chọn với các thiết lập hiện tại."""
        if not self.path or not self.groups:
            return None
        return engine.prepare(self.groups[self.track_index], speed=self.speed, lead=self.lead / 1000.0)

    def describe_song(self):
        song = self.current_song()
        if not song:
            return
        self.duration, self.note_count = song["duration"], len(song["mono"])
        name, name_font, limit = os.path.splitext(os.path.basename(self.path))[0], self.font(10, "bold"), self.s(228)
        while name_font.measure(name) > limit and len(name) > 4:
            name = name[:-2].rstrip() + "…"
        self.canvas.itemconfigure(self.name_id, text=name)
        detail = "%s  ·  %d nốt" % (clock(self.duration), self.note_count)
        if song["sharps"]:
            detail += "  ·  %d nốt thăng" % song["sharps"]
        if song["folded"]:
            detail += "  ·  gấp %d" % song["folded"]
        self.canvas.itemconfigure(self.detail_id, text=detail)
        self.canvas.itemconfigure(self.track_id, text="%d/%d" % (self.track_index + 1, len(self.groups)))

    # ------------------------------------------------------------ thổi / dừng

    @property
    def playing(self):
        return self.player is not None and self.player.playing

    def own_window_in_front(self):
        return user32.GetForegroundWindow() == user32.GetParent(self.root.winfo_id())

    def play_clicked(self):
        """Nút tròn: đang thổi thì dừng, chưa thổi thì thổi."""
        if self.playing or self.countdown_job:
            self.stop("đã dừng")
        else:
            self.start_clicked()

    def start_clicked(self):
        """Bấm chuột để thổi: đếm ngược để kịp chuyển sang game."""
        if self.playing or self.countdown_job or self.binding:
            return
        if not self.current_song():
            self.show_ready()
            return
        self.countdown = COUNTDOWN_SECONDS
        self.set_state("count")
        self.count_down()

    def count_down(self):
        if self.countdown > 0:
            self.set_message("Bấm vào cửa sổ game ngay · bắt đầu thổi sau %d giây" % self.countdown)
            self.countdown -= 1
            self.countdown_job = self.root.after(1000, self.count_down)
        else:
            self.countdown_job = None
            self.start()

    def start(self):
        song = self.current_song()
        if not song:
            self.set_state("idle")
            self.show_ready()
            return
        if self.own_window_in_front():
            self.set_state("idle")
            self.set_message("Bạn đang ở cửa sổ tool. Bấm vào cửa sổ game rồi bấm %s" % self.keys["start"][1])
            return
        self.duration = song["duration"]
        self.player = engine.Player(song["events"], loop=self.loop, on_done=self.finished.append)
        engine.beep(880)
        self.player.start()
        self.set_state("play")
        self.set_message("Đang thổi · bấm %s để dừng" % self.keys["stop"][1])

    def stop(self, reason):
        if self.countdown_job:
            self.root.after_cancel(self.countdown_job)
            self.countdown_job = None
            self.set_state("idle")
            self.set_message("Đã hủy đếm ngược")
        if self.playing:
            self.player.stop(reason)

    def tick(self):
        """Chạy 50 lần/giây: đọc phím tắt, cập nhật vòng tiến độ."""
        start_down = bool(user32.GetAsyncKeyState(self.keys["start"][0]) & 0x8000)
        stop_down = bool(user32.GetAsyncKeyState(self.keys["stop"][0]) & 0x8000)
        if self.binding:
            pass  # đang đổi phím: không coi phím bấm là lệnh
        elif stop_down and not self.stop_was_down:
            self.stop("đã dừng")
        elif start_down and not self.start_was_down and not self.playing and not self.countdown_job:
            self.start()
        self.start_was_down, self.stop_was_down = start_down, stop_down

        if self.finished:
            reason = self.finished.pop()
            engine.beep(440)
            self.set_state("idle")
            self.set_progress(1.0 if reason == "hết bài" else 0.0)
            again = "bấm %s để thổi lại" % self.keys["start"][1]
            if reason == "hết bài":
                self.set_message("Đã thổi xong bài · " + again)
            elif "focus" in reason:
                self.set_message("Đã dừng vì bạn rời khỏi cửa sổ game · " + again)
            else:
                self.set_message("Đã dừng · " + again)
            self.describe_song()
        elif self.playing and self.duration > 0:
            position = min(self.player.position, self.duration)
            self.set_progress(position / self.duration)
            self.canvas.itemconfigure(self.detail_id, text="%s / %s" % (clock(position), clock(self.duration)))
        self.root.after(20, self.tick)

    # ------------------------------------------------------------ khác

    def restart_as_admin(self):
        program = sys.executable
        arguments = "" if FROZEN else '"%s"' % os.path.abspath(__file__)
        result = ctypes.windll.shell32.ShellExecuteW(None, "runas", program, arguments, BASE_DIR, 1)
        if result > 32:
            self.close()

    def close(self):
        self.stop("đóng ứng dụng")
        ctypes.windll.winmm.timeEndPeriod(1)
        self.root.destroy()


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # chữ nét trên màn hình phóng to
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
