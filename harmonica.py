#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tự thổi kèn harmonica trong Delta Force từ file MIDI hoặc .harm.

Chỉ dùng thư viện chuẩn của Python. Chương trình chỉ gửi phím và chuột giả lập
(Windows SendInput) tới cửa sổ đang ở phía trước; không đọc/ghi bộ nhớ game,
không chạm vào file game, không có gì để né anti-cheat.

Bảng phím trong game:
    Z X C V B N M ,   = đô rê mi fa sol la si đô'
    Giữ chuột trái    = xuống một quãng tám   (Cúi xuống)
    Giữ chuột giữa    = thăng nửa cung        (Nửa cung)
    Giữ chuột phải    = lên một quãng tám     (Ngẩng lên)

Dùng:
    python harmonica.py                     chọn bài trong thư mục songs/
    python harmonica.py songs/bai.mid       mở thẳng một bài
    python harmonica.py bai.mid --dry-run   chỉ in ra phím sẽ bấm, không gửi gì
    python harmonica.py bai.mid --list-tracks

Trong game: mở kèn lên, F9 = bắt đầu / dừng, F10 = dừng khẩn cấp.
"""

import argparse
import bisect
import ctypes
import json
import os
import re
import struct
import sys
import threading
import time
import unicodedata

IS_WINDOWS = sys.platform == "win32"

# --------------------------------------------------------------------------
# Âm vực của kèn
# --------------------------------------------------------------------------

BASE_PITCH = 60  # nốt MIDI ứng với phím Z khi không giữ chuột (C4)
LOW_REL, HIGH_REL = -12, 25  # từ đô trầm (trái+Z) tới đô# cao nhất (phải+giữa+,)

NATURAL_KEYS = {0: "Z", 2: "X", 4: "C", 5: "V", 7: "B", 9: "N", 11: "M", 12: ","}
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_name(pitch):
    return "%s%d" % (NOTE_NAMES[pitch % 12], pitch // 12 - 1)


def fingerings(pitch):
    """Mọi cách bấm ra nốt này: danh sách (quãng tám -1/0/1, phím, có thăng)."""
    rel = pitch - BASE_PITCH
    found = []
    for octave in (0, -1, 1):
        for sharp in (False, True):
            key = NATURAL_KEYS.get(rel - 12 * octave - (1 if sharp else 0))
            if key:
                found.append((octave, key, sharp))
    plain = [f for f in found if not f[2]]
    return plain or found  # có cách không cần thăng thì bỏ cách có thăng


def in_range(pitch):
    return LOW_REL <= pitch - BASE_PITCH <= HIGH_REL


# --------------------------------------------------------------------------
# Đọc file MIDI
# --------------------------------------------------------------------------


def _read_varlen(data, i):
    value = 0
    while True:
        byte = data[i]
        i += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, i


def parse_midi(path):
    """Trả về (notes, tempos, division, names).

    notes: danh sách (track, kênh, tick bắt đầu, tick kết thúc, cao độ)
    """
    with open(path, "rb") as handle:
        data = handle.read()
    if data[:4] == b"RIFF":  # file .rmi bọc MIDI bên trong
        data = data[max(data.find(b"MThd"), 0):]
    if data[:4] != b"MThd":
        raise ValueError("Không phải file MIDI hợp lệ")
    header_len, _fmt, track_count, division = struct.unpack(">IHHH", data[4:14])
    if division & 0x8000:
        raise ValueError("File MIDI dùng thời gian SMPTE, chưa hỗ trợ")

    notes, tempos, names = [], [], {}
    pos = 8 + header_len
    for track in range(track_count):
        while pos + 8 <= len(data) and data[pos:pos + 4] != b"MTrk":
            pos += 8 + struct.unpack(">I", data[pos + 4:pos + 8])[0]
        if pos + 8 > len(data):
            break
        length = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        i = pos + 8
        end = min(i + length, len(data))
        pos = i + length

        tick, status, active = 0, 0, {}
        try:
            while i < end:
                delta, i = _read_varlen(data, i)
                tick += delta
                if data[i] & 0x80:
                    status = data[i]
                    i += 1
                elif status < 0x80:
                    raise ValueError("Dữ liệu MIDI hỏng ở track %d" % track)

                if status == 0xFF:  # meta
                    meta_type = data[i]
                    size, i = _read_varlen(data, i + 1)
                    payload = data[i:i + size]
                    i += size
                    if meta_type == 0x51 and size == 3:
                        tempos.append((tick, int.from_bytes(payload, "big")))
                    elif meta_type == 0x03:
                        names.setdefault(track, payload.decode("utf-8", "replace").strip())
                    elif meta_type == 0x2F:
                        break
                elif status in (0xF0, 0xF7):  # sysex
                    size, i = _read_varlen(data, i)
                    i += size
                else:
                    kind, channel = status & 0xF0, status & 0x0F
                    if kind in (0xC0, 0xD0):
                        i += 1
                        continue
                    pitch, velocity = data[i], data[i + 1]
                    i += 2
                    if kind == 0x90 and velocity > 0:
                        active.setdefault((channel, pitch), []).append(tick)
                    elif kind == 0x80 or kind == 0x90:
                        starts = active.get((channel, pitch))
                        if starts:
                            notes.append((track, channel, starts.pop(0), tick, pitch))
        except IndexError:
            pass  # track bị cắt cụt: giữ những gì đã đọc được
        for (channel, pitch), starts in active.items():
            for start in starts:
                notes.append((track, channel, start, max(tick, start + 1), pitch))
    return notes, tempos, division, names


def tick_converter(tempos, division):
    """Hàm đổi tick sang giây, có tính các lần đổi tempo."""
    segments = [(0, 0.0, 500000)]
    for tick, micros in sorted(set(tempos)):
        last_tick, last_sec, last_micros = segments[-1]
        seconds = last_sec + (tick - last_tick) * last_micros / 1e6 / division
        segments.append((tick, seconds, micros))
    ticks = [seg[0] for seg in segments]

    def to_seconds(tick):
        start_tick, start_sec, micros = segments[bisect.bisect_right(ticks, tick) - 1]
        return start_sec + (tick - start_tick) * micros / 1e6 / division

    return to_seconds


def group_tracks(notes, names):
    """Gom nốt theo (track, kênh), bỏ kênh trống (kênh 10)."""
    groups = {}
    for track, channel, start, end, pitch in notes:
        if channel == 9:
            continue
        groups.setdefault((track, channel), []).append((start, end, pitch))
    result = []
    for (track, channel), items in sorted(groups.items()):
        pitches = [p for _, _, p in items]
        result.append({
            "track": track,
            "channel": channel,
            "name": names.get(track, ""),
            "notes": items,
            "count": len(items),
            "low": min(pitches),
            "high": max(pitches),
            "mean": sum(pitches) / len(pitches),
        })
    return result


def pick_melody(groups):
    """Đoán track giai điệu: đủ nhiều nốt và có cao độ trung bình cao nhất."""
    most = max(g["count"] for g in groups)
    candidates = [g for g in groups if g["count"] >= 0.25 * most]
    return max(candidates, key=lambda g: g["mean"])


# --------------------------------------------------------------------------
# Đọc file .harm (định dạng của trang df-harmonica-tiles)
# --------------------------------------------------------------------------

HARM_KEYS = {"Z": 0, "X": 2, "C": 4, "V": 5, "B": 7, "N": 9, "M": 11, ",": 12}
HARM_LABELS = {
    "giu chuot trai": ("L", True), "tha chuot trai": ("L", False), "l": ("L", True), "/l": ("L", False),
    "giu chuot phai": ("R", True), "tha chuot phai": ("R", False), "r": ("R", True), "/r": ("R", False),
    "giu scroll": ("S", True), "tha scroll": ("S", False), "s": ("S", True), "/s": ("S", False),
}


def _plain(text):
    """Chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng."""
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return " ".join("".join(ch for ch in text if not unicodedata.combining(ch)).split())


def _beats(text):
    if "/" in text:
        top, bottom = text.split("/", 1)
        value = float(top) / float(bottom)
    else:
        value = float(text)
    if value <= 0:
        raise ValueError(text)
    return value


def parse_harm(path):
    """Trả về (notes theo giây, tên bài, danh sách cảnh báo)."""
    with open(path, encoding="utf-8-sig") as handle:
        lines = handle.read().splitlines()

    bpm, sharp, title = 90.0, 1, ""
    sections, current, order = {}, "Main", []  # tên đoạn -> các dòng nốt
    warnings = []
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        if line.startswith("#"):
            current = line.lstrip("#").strip()
            sections[current] = []
            continue
        if line.startswith("@"):
            name, _, value = line[1:].partition(" ")
            name, value = name.lower(), value.strip()
            try:
                if name == "bpm":
                    bpm = _beats(value)
                elif name == "scroll":
                    sharp = -1 if int(value) < 0 else 1
                elif name == "title":
                    title = value
                elif name == "repeat":
                    wanted = sections.get(value)
                    if wanted is None:
                        matches = [k for k in sections if _plain(k) == _plain(value)]
                        wanted = sections[matches[-1]] if matches else None
                    if wanted is None:
                        warnings.append("dòng %d: @repeat không thấy đoạn '%s'" % (number, value))
                    else:
                        sections.setdefault(current, []).extend(wanted)
                        order.extend(wanted)
            except ValueError:
                warnings.append("dòng %d: giá trị không hợp lệ cho @%s" % (number, name))
            continue
        line = re.sub(r"^(\d+/\d+\s+)+", "", line)  # dấu phần của donate text
        lyric = re.match(r"^[^\[\]]*?:\s+", line)  # lời bài hát kiểu cũ ở đầu dòng
        if lyric:
            line = line[lyric.end():]
        if line:
            sections.setdefault(current, []).append((number, line))
            order.append((number, line))

    notes, beat, held = [], 0.0, set()
    second = 60.0 / bpm
    for number, line in order:
        for token in re.findall(r"\[[^\]]*\]|\S+", line):
            if token.startswith("["):
                label = HARM_LABELS.get(_plain(token[1:-1]))
                if not label:
                    warnings.append("dòng %d: nhãn lạ %s" % (number, token))
                elif label[1]:
                    held.add(label[0])
                else:
                    held.discard(label[0])
                continue
            body, _, length = token.partition("*")
            parts = []
            try:
                total = _beats(length) if length else 1.0
                for part in body.split("-"):
                    prefix, _, key = part.rpartition(":")
                    key, prefix = key.upper(), set(prefix.upper())
                    if key != "_" and key not in HARM_KEYS or not prefix <= set("LRS"):
                        raise ValueError(part)
                    parts.append((key, prefix))
            except ValueError:
                warnings.append("dòng %d: bỏ qua token lạ '%s'" % (number, token))
                continue
            each = total / len(parts)
            for key, prefix in parts:
                if key != "_":
                    mods = held | prefix
                    pitch = BASE_PITCH + HARM_KEYS[key]
                    pitch += 12 * (("R" in mods) - ("L" in mods)) + (sharp if "S" in mods else 0)
                    notes.append((beat * second, (beat + each) * second, pitch))
                beat += each
    return notes, title, warnings


# --------------------------------------------------------------------------
# Đọc sheet của game Sky (file .txt / .json từ Sky Music Nightly, Sky Studio)
# --------------------------------------------------------------------------

SKY_STEPS = (0, 2, 4, 5, 7, 9, 11)  # 15 phím của Sky là hai quãng tám đô trưởng


def read_sky_sheet(path):
    """Trả về (tên bài, danh sách (mili giây, [các phím 0-14 bấm cùng lúc]))."""
    with open(path, "rb") as handle:
        raw = handle.read()
    data = None
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            data = json.loads(raw.decode(encoding))
            break
        except (UnicodeError, ValueError):
            continue
    if isinstance(data, list) and data:
        data = data[0]
    if not isinstance(data, dict):
        raise ValueError("không phải sheet Sky hợp lệ")
    if str(data.get("data", {}).get("appName", "Sky")).lower() == "genshin":
        raise ValueError("sheet cho Genshin, không phải Sky")

    hits = []  # (ms, phím)
    try:
        if "columns" in data:  # bản soạn: mỗi cột là một nhịp, có thể chia 2/4/8
            beat = 60000.0 / float(data.get("bpm") or 220)
            now = 0.0
            for changer, notes in (column[:2] for column in data["columns"]):
                hits.extend((now, int(note[0])) for note in notes)
                now += beat * 0.5 ** int(changer)
        elif "songNotes" in data:  # định dạng cũ: {"time": ms, "key": "1Key5"}
            for note in data["songNotes"]:
                hits.append((float(note["time"]), int(str(note["key"]).split("Key")[-1])))
        elif "notes" in data:  # bản thu: [phím, ms, lớp]
            hits.extend((float(note[1]), int(note[0])) for note in data["notes"])
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError("sheet Sky hỏng: %s" % error)

    moments = []
    for when, key in sorted(hits):
        if not 0 <= key <= 14:
            continue
        if moments and when - moments[-1][0] < 30:
            moments[-1][1].append(key)
        else:
            moments.append((when, [key]))
    if not moments:
        raise ValueError("sheet không có nốt nào")
    return str(data.get("name", "")), moments


def parse_sky(path):
    """Lấy giai điệu từ sheet Sky: nốt cao nhất mỗi thời điểm, bỏ các nốt trầm đệm đứng riêng."""
    title, moments = read_sky_sheet(path)
    top = [(when, max(keys)) for when, keys in moments]
    melody = []
    for index, (when, key) in enumerate(top):
        around = sorted(k for _, k in top[max(0, index - 6):index + 7])
        if key > around[len(around) // 2] - 6:  # thấp hơn giai điệu quanh đó cả quãng bảy: là bè trầm
            melody.append((when, key))
    notes = []
    for index, (when, key) in enumerate(melody):
        following = melody[index + 1][0] if index + 1 < len(melody) else when + 600
        pitch = BASE_PITCH + 12 * (key // 7) + SKY_STEPS[key % 7]
        notes.append((when / 1000.0, min(following, when + 1000) / 1000.0, pitch))
    return notes, title


# --------------------------------------------------------------------------
# Chuyển thành giai điệu một bè, vừa âm vực kèn
# --------------------------------------------------------------------------


def to_monophonic(notes):
    """notes: (giây bắt đầu, giây kết thúc, cao độ). Hợp âm thì giữ nốt cao nhất."""
    mono = []
    for start, end, pitch in sorted(notes, key=lambda n: (n[0], -n[2])):
        if mono and start - mono[-1][0] < 0.03:  # cùng lúc với nốt trước
            if pitch > mono[-1][2]:
                mono[-1] = (mono[-1][0], end, pitch)
            continue
        if mono and mono[-1][1] > start:
            mono[-1] = (mono[-1][0], start, mono[-1][2])
        mono.append((start, end, pitch))
    return [(s, max(e, s + 0.03), p) for s, e, p in mono]


def auto_transpose(mono):
    """Chọn dịch quãng tám để nhiều nốt nằm trong âm vực nhất, rồi ít phải giữ chuột nhất."""
    def score(shift):
        inside = sum(1 for _, _, p in mono if in_range(p + shift))
        with_mouse = sum(1 for _, _, p in mono if not 0 <= p + shift - BASE_PITCH <= 12)
        return (-inside, with_mouse, abs(shift))

    return min((-36, -24, -12, 0, 12, 24, 36), key=score)


def fit_to_range(mono, shift):
    """Dịch tông; nốt vẫn nằm ngoài thì gấp quãng tám vào trong. Trả về (mono, số nốt bị gấp)."""
    fitted, folded = [], 0
    for start, end, pitch in mono:
        pitch += shift
        if not in_range(pitch):
            folded += 1
            while pitch - BASE_PITCH < LOW_REL:
                pitch += 12
            while pitch - BASE_PITCH > HIGH_REL:
                pitch -= 12
        fitted.append((start, end, pitch))
    return fitted, folded


def choose_fingerings(mono):
    """Mỗi nốt một cách bấm, ưu tiên giữ nguyên quãng tám đang dùng để ít đổi chuột."""
    chosen, octave = [], 0
    for _, _, pitch in mono:
        options = fingerings(pitch)
        best = min(options, key=lambda f: (f[0] != octave, abs(f[0])))
        octave = best[0]
        chosen.append(best)
    return chosen


def modifiers_of(fingering):
    octave, _key, sharp = fingering
    mods = set()
    if octave == -1:
        mods.add("L")
    if octave == 1:
        mods.add("R")
    if sharp:
        mods.add("M")
    return mods


def build_events(mono, lead, gap):
    """Lập lịch bấm. Trả về danh sách (giây, thứ tự, 'key'|'mouse', tên, nhấn?).

    lead: chuột đổi trước phím nốt bấy nhiêu giây, vì game đọc phím theo từng khung hình.
    gap:  khoảng nghỉ giữa lúc nhả nốt này và bấm nốt sau.
    """
    fingers = choose_fingerings(mono)
    origin = mono[0][0] - lead - 0.05
    events, held = [], set()
    last_release = 0.0
    for index, (start, end, _pitch) in enumerate(mono):
        start -= origin
        end -= origin
        _octave, key, _sharp = fingers[index]
        want = modifiers_of(fingers[index])

        for name in sorted(held - want):
            events.append((start - lead, 1, "mouse", name, False))
        for name in sorted(want - held):
            events.append((start - lead, 2, "mouse", name, True))
        held = want
        events.append((start, 3, "key", key, True))

        release = end
        if index + 1 < len(mono):
            next_start = mono[index + 1][0] - origin
            next_want = modifiers_of(fingers[index + 1])
            margin = gap + (lead if next_want != want else 0.0)
            release = min(end, next_start - margin)
            release = max(release, min(start + 0.02, next_start - 0.005))
        events.append((release, 0, "key", key, False))
        last_release = release

    for name in sorted(held):
        events.append((last_release + 0.02, 1, "mouse", name, False))
    events.sort(key=lambda e: (e[0], e[1]))
    return events, fingers


def load_tracks(path):
    """Đọc file .mid, .harm hoặc sheet Sky. Trả về (các track với nốt tính bằng giây, cảnh báo)."""
    if path.lower().endswith(".harm"):
        harm_notes, title, warnings = parse_harm(path)
        return group_tracks([(0, 0, s, e, p) for s, e, p in harm_notes], {0: title}), warnings
    if path.lower().endswith(SKY_EXTENSIONS):
        sky_notes, title = parse_sky(path)
        return group_tracks([(0, 0, s, e, p) for s, e, p in sky_notes], {0: title}), []
    notes, tempos, division, names = parse_midi(path)
    to_seconds = tick_converter(tempos, division)
    return group_tracks([(t, c, to_seconds(s), to_seconds(e), p) for t, c, s, e, p in notes], names), []


def prepare(group, speed=1.0, transpose="auto", lead=0.03, gap=0.02):
    """Từ một track lập lịch bấm phím hoàn chỉnh."""
    mono = to_monophonic([(s / speed, e / speed, p) for s, e, p in group["notes"]])
    shift = auto_transpose(mono) if transpose == "auto" else int(transpose)
    mono, folded = fit_to_range(mono, shift)
    events, fingers = build_events(mono, lead, gap)
    return {
        "events": events, "mono": mono, "fingers": fingers, "shift": shift, "folded": folded,
        "duration": events[-1][0], "sharps": sum(1 for f in fingers if f[2]),
    }


# --------------------------------------------------------------------------
# Gửi phím và chuột (Windows)
# --------------------------------------------------------------------------

SCAN_CODES = {"Z": 0x2C, "X": 0x2D, "C": 0x2E, "V": 0x2F, "B": 0x30, "N": 0x31, "M": 0x32, ",": 0x33}
MOUSE_FLAGS = {  # (nhấn, nhả)
    "L": (0x0002, 0x0004),
    "R": (0x0008, 0x0010),
    "M": (0x0020, 0x0040),
}
MOUSE_LABEL = {"L": "chuột trái", "R": "chuột phải", "M": "chuột giữa"}

if IS_WINDOWS:
    from ctypes import wintypes

    ULONG_PTR = ctypes.c_size_t

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

    class INPUT(ctypes.Structure):
        _anonymous_ = ("u",)
        _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    user32.SendInput.restype = wintypes.UINT
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
    user32.GetAsyncKeyState.restype = ctypes.c_short


class Sender:
    """Gửi phím/chuột và nhớ cái gì đang được giữ để nhả sạch khi dừng."""

    def __init__(self):
        self.down = set()

    def send(self, kind, name, press):
        item = INPUT()
        if kind == "key":
            item.type = 1
            item.ki = KEYBDINPUT(0, SCAN_CODES[name], 0x0008 | (0 if press else 0x0002), 0, 0)
        else:
            item.type = 0
            item.mi = MOUSEINPUT(0, 0, 0, MOUSE_FLAGS[name][0 if press else 1], 0, 0)
        user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT))
        if press:
            self.down.add((kind, name))
        else:
            self.down.discard((kind, name))

    def release_all(self):
        for kind, name in sorted(self.down):
            self.send(kind, name, False)


class Player:
    def __init__(self, events, loop=False, on_done=None):
        self.events = events
        self.loop = loop
        self.on_done = on_done
        self.stop_flag = threading.Event()
        self.thread = None
        self.reason = ""
        self.position = 0.0  # giây đã thổi trong lượt hiện tại

    @property
    def playing(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self):
        self.stop_flag.clear()
        self.reason = ""
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self, reason="đã dừng"):
        if self.playing:
            self.reason = self.reason or reason
            self.stop_flag.set()
            self.thread.join(timeout=2)

    def _wait_until(self, target, game_window):
        """Chờ tới thời điểm target. Trả về False nếu phải dừng."""
        while True:
            if self.stop_flag.is_set():
                return False
            remaining = target - time.perf_counter()
            if remaining <= 0:
                return True
            if remaining > 0.004:
                if user32.GetForegroundWindow() != game_window:
                    self.reason = "cửa sổ game mất focus"
                    return False
                time.sleep(min(remaining - 0.002, 0.01))

    def _run(self):
        sender = Sender()
        game_window = user32.GetForegroundWindow()
        try:
            while True:
                began = time.perf_counter()
                for when, _order, kind, name, press in self.events:
                    if not self._wait_until(began + when, game_window):
                        return
                    sender.send(kind, name, press)
                    self.position = when
                if not self.loop:
                    self.reason = "hết bài"
                    return
                if not self._wait_until(time.perf_counter() + 1.0, game_window):
                    return
        finally:
            sender.release_all()
            if self.on_done:
                self.on_done(self.reason or "đã dừng")


# --------------------------------------------------------------------------
# Giao diện dòng lệnh
# --------------------------------------------------------------------------

HOTKEYS = {"F%d" % n: 0x6F + n for n in range(1, 13)}


def beep(frequency, enabled=True):
    if enabled and IS_WINDOWS:
        try:
            import winsound
            winsound.Beep(frequency, 90)
        except RuntimeError:
            pass


SKY_EXTENSIONS = (".txt", ".json", ".skysheet")
SONG_EXTENSIONS = (".mid", ".midi", ".rmi", ".kar", ".harm") + SKY_EXTENSIONS


def choose_song(folder):
    """Liệt kê mọi bài trong thư mục và cho chọn bằng phím mũi tên."""
    songs = []
    if os.path.isdir(folder):
        songs = sorted((f for f in os.listdir(folder) if f.lower().endswith(SONG_EXTENSIONS)), key=str.lower)
    if not songs:
        sys.exit("Chưa có bài nào. Chép file .mid hoặc .harm vào thư mục: %s" % folder)

    try:
        import msvcrt
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            raise ImportError
        os.system("")  # bật mã điều khiển ANSI trên console Windows
    except ImportError:
        for number, name in enumerate(songs, 1):
            print("  %2d. %s" % (number, name))
        while True:
            answer = input("Chọn số bài: ").strip()
            if answer.isdigit() and 1 <= int(answer) <= len(songs):
                return os.path.join(folder, songs[int(answer) - 1])

    index, window = 0, min(len(songs), 15)
    print("Chọn bài: ↑ ↓ để di chuyển, Enter để chọn, Esc để thoát")
    first_draw = True
    while True:
        top = min(max(index - window // 2, 0), len(songs) - window)
        if not first_draw:
            sys.stdout.write("\x1b[%dA" % window)
        first_draw = False
        for row in range(top, top + window):
            pointer = " ▶ " if row == index else "   "
            sys.stdout.write("\x1b[2K%s%s\n" % (pointer, songs[row]))
        sys.stdout.flush()
        key = msvcrt.getwch()
        if key in ("\x00", "\xe0"):
            key = msvcrt.getwch()
            if key == "H":
                index = (index - 1) % len(songs)
            elif key == "P":
                index = (index + 1) % len(songs)
            elif key == "G":
                index = 0
            elif key == "O":
                index = len(songs) - 1
        elif key == "\r":
            print()
            return os.path.join(folder, songs[index])
        elif key in ("\x1b", "\x03"):
            sys.exit(0)


def describe(fingering):
    octave, key, sharp = fingering
    parts = []
    if octave == -1:
        parts.append("chuột trái")
    if octave == 1:
        parts.append("chuột phải")
    if sharp:
        parts.append("chuột giữa")
    parts.append(key)
    return " + ".join(parts)


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Tự thổi kèn harmonica trong Delta Force từ file MIDI.")
    parser.add_argument("midi", nargs="?", help="file .mid hoặc .harm (bỏ trống để chọn trong thư mục songs/)")
    parser.add_argument("--track", type=int, help="số thứ tự track giai điệu (xem --list-tracks)")
    parser.add_argument("--list-tracks", action="store_true", help="liệt kê các track rồi thoát")
    parser.add_argument("--transpose", default="auto", help="dịch tông theo nửa cung, hoặc 'auto' (mặc định)")
    parser.add_argument("--speed", type=float, default=1.0, help="tốc độ, ví dụ 0.8 là chậm hơn (mặc định 1.0)")
    parser.add_argument("--lead", type=float, default=30, help="chuột đổi trước phím nốt bao nhiêu ms (mặc định 30)")
    parser.add_argument("--gap", type=float, default=20, help="nghỉ giữa hai nốt bao nhiêu ms (mặc định 20)")
    parser.add_argument("--loop", action="store_true", help="lặp lại bài cho tới khi dừng")
    parser.add_argument("--start-key", default="F9", choices=sorted(HOTKEYS), help="phím bắt đầu/dừng (mặc định F9)")
    parser.add_argument("--stop-key", default="F10", choices=sorted(HOTKEYS), help="phím dừng khẩn cấp (mặc định F10)")
    parser.add_argument("--dry-run", action="store_true", help="chỉ in ra phím sẽ bấm, không gửi gì")
    parser.add_argument("--no-beep", action="store_true", help="tắt tiếng bíp báo bắt đầu/dừng")
    args = parser.parse_args()

    if args.speed <= 0:
        sys.exit("--speed phải lớn hơn 0")
    path = args.midi or choose_song(os.path.join(here, "songs"))
    try:
        groups, warnings = load_tracks(path)
    except (OSError, ValueError, struct.error) as error:
        sys.exit("Không đọc được %s: %s" % (path, error))
    for warning in warnings:
        print("Cảnh báo: %s" % warning)
    if not groups:
        sys.exit("File không có nốt nhạc nào.")

    if args.list_tracks:
        print(" Số  Track Kênh  Số nốt  Âm vực      Tên")
        for number, group in enumerate(groups, 1):
            print("%3d  %5d %4d  %6d  %-4s - %-4s %s" % (
                number, group["track"], group["channel"] + 1, group["count"],
                note_name(group["low"]), note_name(group["high"]), group["name"]))
        return

    if args.track is not None:
        if not 1 <= args.track <= len(groups):
            sys.exit("--track phải từ 1 đến %d (xem --list-tracks)" % len(groups))
        group = groups[args.track - 1]
    else:
        group = pick_melody(groups)
    try:
        song = prepare(group, args.speed, args.transpose, args.lead / 1000.0, args.gap / 1000.0)
    except ValueError:
        sys.exit("--transpose phải là số nguyên hoặc 'auto'")
    mono, fingers, events = song["mono"], song["fingers"], song["events"]
    shift, folded, duration = song["shift"], song["folded"], song["duration"]

    print("Bài:      %s" % os.path.basename(path))
    print("Track:    số %d trong %d%s" % (
        groups.index(group) + 1, len(groups), "  (%s)" % group["name"] if group["name"] else ""))
    print("Nốt:      %d nốt, dài %d:%02d, tốc độ x%g" % (len(mono), duration // 60, duration % 60, args.speed))
    print("Dịch tông: %+d nửa cung%s" % (shift, " (tự chọn)" if args.transpose == "auto" else ""))
    sharps = sum(1 for f in fingers if f[2])
    if sharps:
        print("Nốt thăng: %d nốt cần giữ chuột giữa" % sharps)
    if folded:
        print("Lưu ý:    %d nốt nằm ngoài âm vực kèn, đã gấp quãng tám vào trong" % folded)

    if args.dry_run:
        print()
        print("   Giây  Nốt   Bấm")
        origin = mono[0][0]
        for (start, end, pitch), fingering in zip(mono, fingers):
            print("%7.2f  %-4s  %-28s (%.2fs)" % (start - origin, note_name(pitch), describe(fingering), end - start))
        return

    if not IS_WINDOWS:
        sys.exit("Chỉ gửi phím được trên Windows. Dùng --dry-run để xem trước.")
    if not ctypes.windll.shell32.IsUserAnAdmin():
        print("Lưu ý:    chưa chạy bằng quyền Administrator. Nếu game không nhận phím,")
        print("          hãy mở lại bằng run-admin.bat.")

    ctypes.windll.winmm.timeBeginPeriod(1)
    done_message = []
    player = Player(events, loop=args.loop, on_done=done_message.append)
    start_vk, stop_vk = HOTKEYS[args.start_key], HOTKEYS[args.stop_key]

    print()
    print("Sẵn sàng. Vào game, mở kèn lên rồi bấm:")
    print("  %-4s bắt đầu thổi / dừng" % args.start_key)
    print("  %-4s dừng khẩn cấp" % args.stop_key)
    print("  Ctrl+C ở cửa sổ này để thoát")
    start_was_down = stop_was_down = False
    try:
        while True:
            start_down = bool(user32.GetAsyncKeyState(start_vk) & 0x8000)
            stop_down = bool(user32.GetAsyncKeyState(stop_vk) & 0x8000)
            if stop_down and not stop_was_down and player.playing:
                player.stop()
            elif start_down and not start_was_down:
                if player.playing:
                    player.stop()
                else:
                    while user32.GetAsyncKeyState(start_vk) & 0x8000:
                        time.sleep(0.01)  # chờ nhả phím tắt rồi mới thổi
                    beep(880, not args.no_beep)
                    print("▶ Đang thổi...")
                    player.start()
            start_was_down, stop_was_down = start_down, stop_down
            if done_message:
                print("■ Dừng: %s" % done_message.pop())
                beep(440, not args.no_beep)
            time.sleep(0.015)
    except KeyboardInterrupt:
        player.stop()
        print("Thoát.")
    finally:
        ctypes.windll.winmm.timeEndPeriod(1)


if __name__ == "__main__":
    main()
