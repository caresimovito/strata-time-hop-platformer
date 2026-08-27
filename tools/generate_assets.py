#!/usr/bin/env python3
"""Generate original SNES-style pixel art, SFX, music, and Android icons for Strata."""
from __future__ import annotations

import math
import os
import struct
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "tools" / "art"
SPR = ROOT / "assets" / "sprites"
SFX = ROOT / "assets" / "sfx"
MUS = ROOT / "assets" / "music"
ANDROID_RES = ROOT / "android" / "res"
SHOTS = ROOT / "screenshots"

for d in (SPR, SFX, MUS, SHOTS):
    d.mkdir(parents=True, exist_ok=True)

MAGENTA = (255, 0, 255)


def h32(x: int, y: int, s: int = 0) -> int:
    n = (x * 374761393 + y * 668265263 + s * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return n


def n01(x: int, y: int, s: int = 0) -> float:
    return h32(x, y, s) / 4294967295.0


def mix(a, b, t: float):
    t = max(0.0, min(1.0, t))
    n = min(len(a), len(b))
    out = [int(a[i] + (b[i] - a[i]) * t) for i in range(n)]
    if len(a) == 4 and n < 4:
        out.append(int(a[3]))
    return tuple(out)


def rgb(c):
    return (int(c[0]), int(c[1]), int(c[2]), 255 if len(c) < 4 else int(c[3]))


class Pix:
    def __init__(self, w: int, h: int, fill=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.px = np.zeros((h, w, 4), dtype=np.uint8)
        if fill[3] if len(fill) > 3 else 0:
            self.px[:, :] = rgb(fill)

    def pset(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y, x] = rgb(c)

    def pget(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return tuple(int(v) for v in self.px[y, x])
        return (0, 0, 0, 0)

    def rect(self, x, y, w, h, c):
        for yy in range(h):
            for xx in range(w):
                self.pset(x + xx, y + yy, c)

    def hline(self, x, y, w, c):
        for xx in range(w):
            self.pset(x + xx, y, c)

    def vline(self, x, y, h, c):
        for yy in range(h):
            self.pset(x, y + yy, c)

    def circle(self, cx, cy, r, c, fill=True):
        r2 = r * r
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                d = x * x + y * y
                if fill and d <= r2:
                    self.pset(cx + x, cy + y, c)
                elif not fill and abs(d - r2) <= r:
                    self.pset(cx + x, cy + y, c)

    def blit(self, other: "Pix", dx, dy, flip=False):
        for y in range(other.h):
            for x in range(other.w):
                sx = other.w - 1 - x if flip else x
                c = other.pget(sx, y)
                if c[3] == 0:
                    continue
                self.pset(dx + x, dy + y, c)

    def outline(self, col=(12, 10, 14, 255), skip_alpha=True):
        src = self.px.copy()
        h, w = self.h, self.w
        for y in range(h):
            for x in range(w):
                if src[y, x, 3] == 0:
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and src[ny, nx, 3] > 0:
                            self.px[y, x] = rgb(col)
                            break

    def to_image(self) -> Image.Image:
        return Image.fromarray(self.px, "RGBA")

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.to_image().save(path)


# --- palettes matching attached art direction ---
ERAS = ["pre", "anc", "med", "ind", "now", "fut"]
PAL = {
    "pre": {
        "fill": (62, 42, 32),
        "fill2": (48, 32, 24),
        "hi": (118, 84, 58),
        "top": (156, 112, 72),
        "top2": (186, 140, 88),
        "edge": (28, 18, 14),
        "bg": (22, 14, 12),
        "bg2": (38, 24, 18),
        "hazard": (232, 92, 28),
        "hazard2": (255, 168, 40),
        "hazard3": (140, 28, 12),
        "plant": (58, 140, 48),
        "plant2": (92, 186, 64),
        "plant3": (28, 72, 32),
        "special": (232, 220, 196),
        "special2": (180, 168, 148),
        "relic": (255, 168, 48),
        "relic2": (255, 220, 96),
        "accent": (66, 227, 244),
        "sky": (18, 12, 10),
    },
    "anc": {
        "fill": (168, 124, 72),
        "fill2": (132, 92, 48),
        "hi": (212, 176, 112),
        "top": (232, 204, 140),
        "top2": (244, 224, 168),
        "edge": (88, 56, 28),
        "bg": (92, 58, 32),
        "bg2": (120, 78, 42),
        "hazard": (186, 48, 32),
        "hazard2": (220, 96, 48),
        "hazard3": (80, 24, 16),
        "plant": (72, 128, 56),
        "plant2": (48, 96, 40),
        "plant3": (28, 64, 28),
        "special": (212, 168, 48),
        "special2": (140, 108, 32),
        "relic": (255, 196, 64),
        "relic2": (255, 236, 140),
        "accent": (66, 227, 244),
        "sky": (196, 148, 72),
    },
    "med": {
        "fill": (72, 74, 82),
        "fill2": (52, 54, 62),
        "hi": (112, 116, 124),
        "top": (96, 78, 58),
        "top2": (140, 108, 72),
        "edge": (28, 28, 32),
        "bg": (32, 30, 36),
        "bg2": (48, 42, 52),
        "hazard": (160, 40, 36),
        "hazard2": (200, 80, 48),
        "hazard3": (60, 16, 14),
        "plant": (48, 96, 52),
        "plant2": (72, 48, 36),
        "plant3": (28, 64, 32),
        "special": (140, 36, 32),
        "special2": (196, 64, 40),
        "relic": (220, 168, 48),
        "relic2": (255, 212, 96),
        "accent": (66, 227, 244),
        "sky": (24, 22, 32),
    },
    "ind": {
        "fill": (74, 78, 84),
        "fill2": (52, 54, 58),
        "hi": (118, 122, 128),
        "top": (92, 70, 48),
        "top2": (156, 96, 48),
        "edge": (24, 24, 26),
        "bg": (28, 26, 24),
        "bg2": (44, 40, 36),
        "hazard": (200, 140, 48),
        "hazard2": (232, 196, 96),
        "hazard3": (90, 50, 20),
        "plant": (64, 72, 48),
        "plant2": (120, 64, 32),
        "plant3": (40, 48, 32),
        "special": (176, 96, 40),
        "special2": (96, 108, 116),
        "relic": (255, 140, 48),
        "relic2": (255, 196, 80),
        "accent": (66, 227, 244),
        "sky": (22, 20, 18),
    },
    "now": {
        "fill": (86, 88, 94),
        "fill2": (64, 66, 72),
        "hi": (128, 132, 140),
        "top": (72, 76, 84),
        "top2": (48, 52, 60),
        "edge": (28, 28, 32),
        "bg": (18, 22, 36),
        "bg2": (32, 40, 58),
        "hazard": (232, 196, 32),
        "hazard2": (16, 16, 16),
        "hazard3": (80, 64, 8),
        "plant": (40, 96, 56),
        "plant2": (186, 48, 48),
        "plant3": (24, 64, 40),
        "special": (48, 96, 186),
        "special2": (24, 48, 96),
        "relic": (255, 120, 64),
        "relic2": (255, 180, 96),
        "accent": (66, 227, 244),
        "sky": (12, 16, 32),
    },
    "fut": {
        "fill": (36, 32, 58),
        "fill2": (22, 20, 42),
        "hi": (72, 64, 110),
        "top": (32, 210, 220),
        "top2": (18, 140, 160),
        "edge": (10, 8, 22),
        "bg": (16, 10, 32),
        "bg2": (28, 16, 52),
        "hazard": (236, 48, 160),
        "hazard2": (255, 120, 200),
        "hazard3": (80, 12, 48),
        "plant": (148, 32, 120),
        "plant2": (88, 24, 96),
        "plant3": (48, 16, 64),
        "special": (48, 220, 230),
        "special2": (24, 90, 120),
        "relic": (64, 236, 255),
        "relic2": (180, 255, 255),
        "accent": (66, 227, 244),
        "sky": (12, 8, 28),
    },
}

# Rook
SKIN = (198, 142, 98, 255)
SKIN_S = (150, 96, 62, 255)
SKIN_H = (220, 172, 128, 255)
HAIR = (38, 24, 18, 255)
HAIR_H = (72, 46, 32, 255)
OCHRE = (212, 157, 53, 255)
OCHRE_H = (236, 196, 92, 255)
OCHRE_S = (148, 98, 32, 255)
SHIRT = (214, 210, 202, 255)
PANTS = (52, 54, 60, 255)
PANTS_H = (78, 80, 88, 255)
BOOT = (92, 58, 34, 255)
BOOT_S = (58, 36, 22, 255)
GLOVE = (72, 44, 28, 255)
STRAP = (96, 62, 38, 255)
TEAL = (50, 220, 236, 255)
TEAL_H = (180, 255, 255, 255)
TEAL_S = (20, 120, 140, 255)
GOG = (196, 140, 48, 255)
LENS = (220, 92, 36, 255)
OUT = (18, 12, 10, 255)
PICK = (188, 196, 204, 255)
PICK_S = (120, 128, 140, 255)


def dither_fill(p: Pix, x, y, w, h, c1, c2, seed=0):
    for yy in range(h):
        for xx in range(w):
            t = n01(x + xx, y + yy, seed)
            c = c1 if ((xx + yy) & 1) == 0 or t > 0.35 else c2
            if t > 0.82:
                c = mix(c, (255, 255, 255), 0.12)
            if t < 0.12:
                c = mix(c, (0, 0, 0), 0.18)
            p.pset(x + xx, y + yy, c)


def rock_tile(era: str, kind: str, frame: int = 0) -> Pix:
    pal = PAL[era]
    p = Pix(16, 16)
    base, dark, hi = pal["fill"], pal["fill2"], pal["hi"]
    top, top2, edge = pal["top"], pal["top2"], pal["edge"]

    if kind == "bg":
        dither_fill(p, 0, 0, 16, 16, pal["bg"], pal["bg2"], hash(era) & 255)
        for i in range(6):
            p.pset(2 + (i * 3) % 14, 3 + (i * 5) % 12, mix(pal["bg"], pal["fill"], 0.35))
        return p

    if kind == "hazard":
        if era == "pre":
            for y in range(16):
                for x in range(16):
                    wave = math.sin((x + frame * 2) * 0.6) * 1.5
                    surface = 5 + int(wave)
                    if y > surface:
                        t = (y - surface) / 12
                        c = mix(pal["hazard2"], pal["hazard3"], t)
                        if n01(x, y + frame, 9) > 0.85:
                            c = pal["hazard2"]
                        if ((x + y + frame) % 7) == 0:
                            c = mix(c, (255, 220, 80), 0.35)
                        p.pset(x, y, c)
                    elif y == surface:
                        p.pset(x, y, pal["hazard2"])
                    elif y == surface - 1:
                        p.pset(x, y, mix(pal["hazard"], (255, 240, 160), 0.4))
            # bubbles
            bx = (3 + frame * 3) % 14
            by = 10 - (frame % 4)
            p.pset(bx, by, (255, 230, 140, 255))
            p.pset(bx, by - 1, pal["hazard2"])
        elif era == "fut":
            # magenta laser with chevron accessibility cue
            p.rect(0, 0, 16, 16, (0, 0, 0, 0))
            for y in range(16):
                stripe = (y + frame) % 4
                c = pal["hazard"] if stripe < 2 else pal["hazard2"]
                p.hline(0, y, 16, c)
            # black/white chevrons
            for x in range(0, 16, 4):
                p.pset(x, 2, (255, 255, 255, 255))
                p.pset(x + 1, 3, (20, 20, 24, 255))
                p.pset(x, 13, (20, 20, 24, 255))
                p.pset(x + 1, 12, (255, 255, 255, 255))
        elif era == "now":
            # third rail: yellow-black hazard + sparks
            for y in range(16):
                for x in range(16):
                    band = ((x + y) // 4) & 1
                    p.pset(x, y, pal["hazard"] if band == 0 else pal["hazard2"])
            p.hline(0, 6, 16, (220, 220, 230, 255))
            p.hline(0, 7, 16, (80, 80, 90, 255))
            if frame % 2 == 0:
                p.pset(4 + frame * 3 % 10, 4, TEAL_H)
        elif era == "ind":
            # steam vent grate
            dither_fill(p, 0, 0, 16, 16, pal["fill"], pal["fill2"], 3)
            for x in range(1, 16, 3):
                p.vline(x, 2, 12, pal["edge"])
            for i in range(4):
                p.pset(3 + i * 3, 4 - (frame % 3), (230, 230, 236, 180))
                p.pset(4 + i * 3, 2 - (frame % 3), (200, 200, 210, 120))
        else:
            # spikes: triangular silhouette + dark iron
            p.rect(0, 10, 16, 6, pal["fill2"])
            for i in range(4):
                bx = i * 4
                for h in range(10):
                    w = max(1, 3 - h // 4)
                    p.hline(bx + 2 - w // 2, 10 - h, w, pal["hi"] if h < 3 else pal["fill"])
                    p.pset(bx + 2, 10 - h, (240, 236, 230, 255) if h > 7 else pal["hi"])
        return p

    if kind == "spike":
        p.rect(0, 12, 16, 4, pal["fill2"])
        for i in range(4):
            bx = 1 + i * 4
            for h in range(12):
                half = max(0, 2 - h // 5)
                for xx in range(-half, half + 1):
                    c = pal["special"] if era == "pre" else pal["hi"]
                    if h > 8:
                        c = (245, 240, 230, 255)
                    p.pset(bx + 1 + xx, 12 - h, c)
                p.pset(bx + 1, 12 - h, pal["edge"])
        return p

    if kind in ("convR", "convL"):
        dither_fill(p, 0, 0, 16, 16, pal["fill"], pal["fill2"], 7)
        p.hline(0, 0, 16, pal["top2"])
        p.hline(0, 1, 16, pal["top"])
        p.hline(0, 2, 16, pal["edge"])
        # rollers
        off = frame % 4 if kind == "convR" else (4 - frame % 4)
        for x in range(16):
            band = (x + off) % 4
            c = pal["special"] if band < 2 else pal["fill2"]
            p.pset(x, 3, c)
            p.pset(x, 4, mix(c, pal["edge"], 0.4))
        # chevrons showing direction (accessibility)
        for cx in range(2, 14, 5):
            if kind == "convR":
                p.pset(cx, 8, pal["accent"])
                p.pset(cx + 1, 9, pal["accent"])
                p.pset(cx, 10, pal["accent"])
            else:
                p.pset(cx + 1, 8, pal["accent"])
                p.pset(cx, 9, pal["accent"])
                p.pset(cx + 1, 10, pal["accent"])
        p.hline(0, 15, 16, pal["edge"])
        return p

    if kind == "platform":
        p.rect(0, 0, 16, 6, pal["top"])
        p.hline(0, 0, 16, pal["top2"])
        p.hline(0, 5, 16, pal["edge"])
        for x in range(16):
            if n01(x, 2, 4) > 0.5:
                p.pset(x, 1, pal["top2"])
        if era == "pre":
            # bone underside
            for x in range(2, 15, 4):
                p.pset(x, 6, pal["special"])
                p.pset(x, 7, pal["special"])
                p.pset(x + 1, 8, pal["special2"])
        elif era == "fut":
            p.hline(0, 0, 16, pal["accent"])
            p.hline(0, 1, 16, pal["top"])
            dither_fill(p, 0, 2, 16, 4, pal["fill"], pal["fill2"], 2)
        return p

    if kind == "crumble":
        dither_fill(p, 0, 0, 16, 16, pal["fill"], pal["fill2"], 11)
        p.hline(0, 0, 16, pal["top"])
        for i in range(8):
            x, y = int(n01(i, 3, 1) * 15), int(n01(i, 5, 2) * 15)
            p.pset(x, y, (0, 0, 0, 0))
            p.pset(x + 1, y, pal["edge"])
        p.pset(3, 7, pal["edge"])
        p.pset(12, 10, pal["edge"])
        return p

    if kind == "top":
        dither_fill(p, 0, 0, 16, 16, base, dark, hash(era))
        p.hline(0, 0, 16, top2)
        p.hline(0, 1, 16, top)
        p.hline(0, 2, 16, mix(top, edge, 0.35))
        for x in range(16):
            if n01(x, 0, 6) > 0.7:
                p.pset(x, 0, mix(top2, (255, 255, 255), 0.25))
        if era == "fut":
            p.hline(0, 0, 16, pal["accent"])
            p.hline(0, 1, 16, mix(pal["accent"], pal["fill"], 0.3))
        if era == "pre":
            # moss flecks
            for x in range(1, 15, 3):
                if n01(x, 1, 8) > 0.4:
                    p.pset(x, 1, pal["plant"])
        p.vline(0, 0, 16, edge)
        p.vline(15, 0, 16, edge)
        return p

    if kind == "left":
        dither_fill(p, 0, 0, 16, 16, base, dark, 2)
        p.vline(0, 0, 16, edge)
        p.vline(1, 0, 16, hi)
        return p
    if kind == "right":
        dither_fill(p, 0, 0, 16, 16, base, dark, 3)
        p.vline(15, 0, 16, edge)
        p.vline(14, 0, 16, hi)
        return p

    if kind == "pillar":
        dither_fill(p, 4, 0, 8, 16, pal["special"] if era == "anc" else pal["fill"], pal["fill2"], 5)
        p.vline(4, 0, 16, pal["edge"])
        p.vline(11, 0, 16, pal["edge"])
        p.vline(5, 0, 16, pal["hi"])
        if era == "anc":
            p.pset(7, 4, pal["special2"])
            p.pset(8, 8, pal["special2"])
        return p

    if kind == "special":
        if era == "pre":
            # bone
            dither_fill(p, 0, 4, 16, 8, pal["special"], pal["special2"], 1)
            p.hline(0, 4, 16, (255, 248, 230, 255))
            p.hline(0, 11, 16, pal["special2"])
            for x in range(2, 15, 5):
                p.vline(x, 12, 4, pal["special"])
        elif era == "fut":
            dither_fill(p, 0, 0, 16, 16, pal["fill"], pal["fill2"], 4)
            p.hline(0, 0, 16, pal["accent"])
            p.rect(2, 4, 12, 8, pal["fill2"])
            p.pset(8, 8, pal["accent"])
        elif era == "ind":
            dither_fill(p, 0, 0, 16, 16, pal["fill"], pal["fill2"], 4)
            p.circle(8, 8, 6, pal["special2"])
            p.circle(8, 8, 3, pal["fill2"])
            p.pset(8, 2, pal["hi"])
            p.pset(8, 14, pal["hi"])
            p.pset(2, 8, pal["hi"])
            p.pset(14, 8, pal["hi"])
        else:
            dither_fill(p, 0, 0, 16, 16, pal["fill"], pal["hi"], 4)
            p.hline(0, 0, 16, pal["top2"])
        return p

    if kind == "decoA":
        # fern / plant / vine
        p.rect(0, 0, 16, 16, (0, 0, 0, 0))
        stem = pal["plant3"]
        leaf = pal["plant"]
        leaf2 = pal["plant2"]
        p.vline(8, 6, 10, stem)
        for i, (lx, ly) in enumerate(((5, 8), (10, 7), (4, 11), (11, 10), (7, 5), (9, 4))):
            p.pset(lx, ly, leaf if i % 2 == 0 else leaf2)
            p.pset(lx + 1, ly, leaf2)
        p.pset(8, 4, leaf2)
        return p

    if kind == "decoB":
        p.rect(0, 0, 16, 16, (0, 0, 0, 0))
        if era in ("pre", "anc", "med"):
            # torch
            p.rect(7, 8, 2, 8, pal["fill2"])
            p.pset(6, 8, pal["fill"])
            p.pset(9, 8, pal["fill"])
            flame = [(8, 4), (7, 5), (8, 5), (9, 5), (7, 6), (8, 6), (9, 6), (8, 7)]
            cols = [pal["hazard2"], pal["hazard"], pal["relic2"]]
            for i, (fx, fy) in enumerate(flame):
                p.pset(fx, fy - (frame % 2), cols[i % 3])
        elif era == "fut":
            p.rect(2, 2, 12, 12, pal["fill2"])
            p.rect(4, 4, 8, 8, pal["bg"])
            p.pset(8, 8, pal["accent"])
            p.hline(4, 2, 8, pal["hazard"])
        elif era == "now":
            # AC unit
            p.rect(2, 6, 12, 10, pal["fill"])
            for y in range(8, 14, 2):
                p.hline(3, y, 10, pal["edge"])
            p.rect(5, 8, 6, 6, pal["hi"])
        else:
            p.rect(3, 4, 10, 12, pal["fill2"])
            p.hline(3, 4, 10, pal["special"])
        return p

    # default fill / brick
    dither_fill(p, 0, 0, 16, 16, base, dark, hash(kind + era) & 255)
    if kind == "brick":
        for y in range(0, 16, 4):
            p.hline(0, y, 16, pal["edge"])
            off = 0 if (y // 4) % 2 == 0 else 8
            p.vline(off, y, 4, pal["edge"])
            p.vline(off + 8, y, 4, pal["edge"])
    # subtle noise highlight
    for y in range(16):
        for x in range(16):
            if n01(x, y, 21) > 0.93:
                p.pset(x, y, hi)
    p.hline(0, 0, 16, mix(base, edge, 0.5))
    return p


TILE_KINDS = [
    "fill", "top", "left", "right", "platform", "hazard", "convR", "convL",
    "crumble", "decoA", "decoB", "special", "bg", "spike", "pillar", "brick",
]


def make_tiles():
    # 16 tiles * 16px wide = 256, 4 frames * 16 = 64 tall per era, 6 eras
    sheet = Pix(256, 64 * 6)
    for ei, era in enumerate(ERAS):
        for frame in range(4):
            for ki, kind in enumerate(TILE_KINDS):
                t = rock_tile(era, kind, frame)
                sheet.blit(t, ki * 16, ei * 64 + frame * 16)
    sheet.save(SPR / "tiles.png")


def draw_rook_frame(kind: str, frame: int) -> Pix:
    """32x48 side-view Rook, feet at y=47, facing right."""
    p = Pix(32, 48)
    bob = 0
    if kind == "idle":
        bob = (0, 0, 1, 0)[frame % 4]
    gx, gy = 10, 6 + bob  # head origin

    # pick tool
    pick_up = kind == "jump"
    pick_run = kind == "run"
    px = 22
    py = 18 + bob
    if pick_up:
        px, py = 18, 4
    elif pick_run:
        swing = [2, 6, 2, -4][frame % 4]
        px, py = 20, 16 + swing
    elif kind == "fall":
        px, py = 24, 14

    # handle
    for i in range(10):
        p.pset(px - i // 2, py + i, STRAP if i > 6 else (48, 40, 36, 255))
    # head of pick + teal core
    hx, hy = px + 1, py - 1
    if pick_up:
        hx, hy = px, py
    p.pset(hx, hy, PICK)
    p.pset(hx + 1, hy, PICK)
    p.pset(hx - 1, hy, PICK_S)
    p.pset(hx + 2, hy - 1, PICK)
    p.pset(hx - 2, hy - 1, PICK)
    p.pset(hx + 3, hy, PICK_S)
    p.pset(hx - 3, hy, PICK_S)
    p.pset(hx, hy, TEAL_H)
    p.pset(hx + 1, hy + 1, TEAL)
    p.pset(hx - 1, hy + 1, TEAL)
    if frame % 2 == 0:
        p.pset(hx + 2, hy - 2, TEAL_H)

    # legs
    ly = 32 + bob
    if kind == "run":
        cycle = frame % 4
        offsets = [(0, 2, 3, 0), (2, 0, 0, 3), (0, 2, 3, 0), (-1, 1, 1, 2)]
        l1, l2, r1, r2 = offsets[cycle]
        # back leg
        p.rect(12, ly, 3, 8 + l1, PANTS)
        p.rect(12, ly + 8 + l1, 4, 4, BOOT)
        p.hline(12, ly + 11 + l1, 5, BOOT_S)
        # front
        p.rect(16, ly + r1, 3, 8, PANTS)
        p.rect(16, ly + 8 + r1, 4, 4, BOOT)
        p.hline(16, ly + 11 + r1, 5, BOOT_S)
        p.rect(13, ly, 6, 4, PANTS_H)
    elif kind == "jump":
        p.rect(12, ly - 2, 3, 6, PANTS)
        p.rect(17, ly - 1, 3, 6, PANTS)
        p.rect(11, ly + 4, 4, 3, BOOT)
        p.rect(17, ly + 5, 4, 3, BOOT)
    elif kind == "fall":
        p.rect(11, ly, 3, 8, PANTS)
        p.rect(18, ly, 3, 8, PANTS)
        p.rect(10, ly + 8, 4, 4, BOOT)
        p.rect(18, ly + 8, 4, 4, BOOT)
    else:
        p.rect(12, ly, 3, 9, PANTS)
        p.rect(17, ly, 3, 9, PANTS)
        p.rect(12, ly, 8, 3, PANTS_H)
        p.rect(11, ly + 9, 4, 4, BOOT)
        p.rect(17, ly + 9, 4, 4, BOOT)
        p.hline(11, ly + 12, 5, BOOT_S)
        p.hline(17, ly + 12, 5, BOOT_S)

    # torso / ochre jacket
    ty = 16 + bob
    p.rect(10, ty, 12, 16, OCHRE)
    p.rect(10, ty, 12, 2, OCHRE_H)  # collar
    p.pset(10, ty, OCHRE_S)
    p.pset(21, ty, OCHRE_S)
    # popped collar
    p.rect(10, ty - 2, 3, 4, OCHRE_H)
    p.rect(19, ty - 2, 3, 4, OCHRE_H)
    p.pset(10, ty - 2, OCHRE)
    p.pset(21, ty - 2, OCHRE)
    # shirt
    p.rect(14, ty + 1, 4, 3, SHIRT)
    # pockets
    p.rect(11, ty + 6, 3, 3, OCHRE_S)
    p.rect(18, ty + 6, 3, 3, OCHRE_S)
    p.pset(12, ty + 7, OCHRE_H)
    p.pset(19, ty + 7, OCHRE_H)
    # shoulder emblem
    p.pset(20, ty + 3, GOG)
    p.pset(21, ty + 3, TEAL)
    # strap
    for i in range(12):
        p.pset(20 - i // 3, ty + 2 + i, STRAP)
    # belt + chrono device
    p.hline(11, ty + 14, 10, STRAP)
    p.rect(14, ty + 13, 4, 4, TEAL_S)
    p.pset(15, ty + 14, TEAL_H if frame % 2 == 0 else TEAL)
    p.pset(16, ty + 14, TEAL)
    p.pset(15, ty + 15, TEAL)
    p.pset(16, ty + 15, TEAL_H)
    # sleeves / arms
    if kind == "run":
        arm = [1, 4, 1, -2][frame % 4]
        p.rect(21, ty + 4 + arm, 3, 7, OCHRE)
        p.rect(22, ty + 10 + arm, 3, 3, GLOVE)
        p.rect(8, ty + 5 - arm, 3, 6, OCHRE_S)
        p.rect(7, ty + 10 - arm, 3, 3, GLOVE)
    elif kind == "jump":
        p.rect(21, ty + 1, 3, 6, OCHRE)
        p.rect(22, ty + 6, 3, 3, GLOVE)
        p.rect(8, ty + 2, 3, 5, OCHRE_S)
    else:
        p.rect(21, ty + 4, 3, 8, OCHRE)
        p.rect(22, ty + 11, 3, 3, GLOVE)
        p.rect(8, ty + 5, 3, 7, OCHRE_S)
        p.rect(7, ty + 11, 3, 3, GLOVE)

    # head
    p.rect(gx + 2, gy + 4, 10, 9, SKIN)
    p.rect(gx + 3, gy + 5, 8, 7, SKIN_H)
    p.rect(gx + 3, gy + 10, 8, 3, SKIN_S)
    # hair spiky
    spikes = [(3, 2), (5, 0), (7, 1), (9, 0), (11, 2), (4, 3), (8, 2), (10, 3), (6, 2), (2, 4)]
    for sx, sy in spikes:
        p.pset(gx + sx, gy + sy, HAIR)
        p.pset(gx + sx, gy + sy + 1, HAIR)
    p.rect(gx + 3, gy + 3, 8, 3, HAIR)
    p.pset(gx + 6, gy + 1, HAIR_H)
    p.pset(gx + 9, gy + 2, HAIR_H)
    # goggles on forehead
    p.hline(gx + 2, gy + 4, 10, STRAP)
    p.rect(gx + 3, gy + 3, 4, 3, GOG)
    p.rect(gx + 8, gy + 3, 4, 3, GOG)
    p.pset(gx + 4, gy + 4, LENS)
    p.pset(gx + 5, gy + 4, mix(LENS, (255, 200, 80), 0.4))
    p.pset(gx + 9, gy + 4, LENS)
    p.pset(gx + 10, gy + 4, mix(LENS, (255, 200, 80), 0.4))
    # eyes / smirk
    p.pset(gx + 5, gy + 8, HAIR)
    p.pset(gx + 9, gy + 8, HAIR)
    p.pset(gx + 6, gy + 8, (90, 54, 32, 255))
    p.pset(gx + 10, gy + 8, (90, 54, 32, 255))
    p.pset(gx + 10, gy + 11, SKIN_S)
    p.pset(gx + 11, gy + 11, SKIN_S)
    p.pset(gx + 9, gy + 12, SKIN_S)

    p.outline(OUT)
    return p


def extract_rook_hires() -> list[Image.Image] | None:
    path = ART / "rook_sheet_hires.png"
    if not path.exists():
        return None
    im = Image.open(path).convert("RGBA")
    arr = np.array(im)
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    mag = (r > 200) & (g < 80) & (b > 200)
    arr[mag, 3] = 0
    # also treat near-magenta
    mag2 = (r > 180) & (g < 120) & (b > 180) & (np.abs(r.astype(int) - b.astype(int)) < 40)
    arr[mag2, 3] = 0
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 20)
    if len(xs) < 100:
        return None
    # split into 8 columns by x histogram
    w = arr.shape[1]
    col_sum = (alpha > 20).sum(axis=0)
    # find gaps
    threshold = max(5, int(col_sum.max() * 0.02))
    in_sprite = col_sum > threshold
    spans = []
    start = None
    for i, v in enumerate(in_sprite):
        if v and start is None:
            start = i
        if not v and start is not None:
            if i - start > 20:
                spans.append((start, i))
            start = None
    if start is not None and w - start > 20:
        spans.append((start, w))
    if len(spans) < 4:
        # fallback: equal 8 slices of content bbox
        minx, maxx = int(xs.min()), int(xs.max())
        miny, maxy = int(ys.min()), int(ys.max())
        sw = (maxx - minx) // 8
        frames = []
        for i in range(8):
            crop = Image.fromarray(arr).crop((minx + i * sw, miny, minx + (i + 1) * sw, maxy + 1))
            frames.append(crop)
        return frames
    frames = []
    miny, maxy = int(ys.min()), int(ys.max())
    for x0, x1 in spans[:8]:
        crop = Image.fromarray(arr).crop((x0, miny, x1, maxy + 1))
        frames.append(crop)
    while len(frames) < 8:
        frames.append(frames[-1])
    return frames


def pixelate_frame(im: Image.Image, tw=32, th=48) -> Image.Image:
    # trim transparent
    arr = np.array(im)
    a = arr[:, :, 3]
    ys, xs = np.where(a > 20)
    if len(xs) == 0:
        return Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    crop = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    # pad to aspect
    cw, ch = crop.size
    target_aspect = tw / th
    aspect = cw / max(1, ch)
    if aspect > target_aspect:
        nh = int(cw / target_aspect)
        padded = Image.new("RGBA", (cw, nh), (0, 0, 0, 0))
        padded.paste(crop, (0, nh - ch))
        crop = padded
    else:
        nw = int(ch * target_aspect)
        padded = Image.new("RGBA", (nw, ch), (0, 0, 0, 0))
        padded.paste(crop, ((nw - cw) // 2, 0))
        crop = padded
    small = crop.resize((tw, th), Image.Resampling.BOX)
    # posterize-ish
    arr = np.array(small)
    arr[:, :, :3] = (arr[:, :, :3] // 16) * 16
    arr[arr[:, :, 3] < 40] = 0
    return Image.fromarray(arr, "RGBA")


def make_rook():
    sheet = Pix(256, 48)
    kinds = ["idle", "idle", "run", "run", "run", "run", "jump", "fall"]
    frames = [0, 2, 0, 1, 2, 3, 0, 0]
    for i, (k, f) in enumerate(zip(kinds, frames)):
        drawn = draw_rook_frame(k, f)
        sheet.blit(drawn, i * 32, 0)
    sheet.save(SPR / "rook.png")
    sheet.to_image().resize((512, 96), Image.Resampling.NEAREST).save(SPR / "rook_2x.png")


def make_relics():
    sheet = Pix(384, 16)  # 6 eras * 4 frames
    for ei, era in enumerate(ERAS):
        pal = PAL[era]
        for f in range(4):
            p = Pix(16, 16)
            bob = (0, -1, 0, 1)[f]
            cx, cy = 8, 8 + bob
            cols = [pal["relic"], pal["relic2"], pal["accent"] if era == "fut" else pal["relic2"]]
            # diamond
            pts = []
            for dy in range(-6, 7):
                w = 6 - abs(dy)
                for dx in range(-w, w + 1):
                    t = (abs(dx) + abs(dy)) / 12
                    c = mix(cols[1], cols[0], t)
                    if abs(dx) + abs(dy) < 2:
                        c = (255, 255, 255, 255)
                    p.pset(cx + dx, cy + dy, c)
            # sparkle
            p.pset(cx + 3, cy - 4 + f % 2, (255, 255, 255, 255))
            p.outline(OUT)
            sheet.blit(p, ei * 64 + f * 16, 0)
    sheet.save(SPR / "relics.png")


def make_gate():
    sheet = Pix(256, 32)  # 8 frames 32x32: 0-3 inactive, 4-7 active
    for f in range(8):
        p = Pix(32, 32)
        active = f >= 4
        af = f % 4
        # stone/metal ring
        for y in range(32):
            for x in range(32):
                dx, dy = x - 16, y - 16
                d = math.sqrt(dx * dx + dy * dy)
                ang = math.atan2(dy, dx)
                if 11 <= d <= 15:
                    grout = abs(math.sin(ang * 6))
                    c = mix((80, 72, 64), (140, 128, 110), grout)
                    if active:
                        c = mix(c, (40, 180, 190), 0.25)
                    p.pset(x, y, c)
                elif 10.2 <= d < 11:
                    p.pset(x, y, TEAL if active else (60, 60, 70, 255))
                elif d < 10.2 and active:
                    swirl = math.sin(ang * 3 + af * 0.8) * 0.5 + 0.5 if d > 0 else 0
                    c = mix((20, 80, 90), TEAL_H, swirl * (1 - d / 12))
                    p.pset(x, y, c)
                elif d < 10.2:
                    p.pset(x, y, (18, 16, 22, 255))
        # nodes
        for nx, ny in ((16, 2), (16, 29), (2, 16), (29, 16)):
            p.pset(nx, ny, TEAL_H if active else (80, 80, 90, 255))
            p.pset(nx + 1, ny, TEAL if active else (60, 60, 70, 255))
        p.outline(OUT)
        sheet.blit(p, f * 32, 0)
    sheet.save(SPR / "gate.png")


def make_sauropod():
    p = Pix(112, 32)
    body = (64, 140, 62, 255)
    body_s = (36, 88, 40, 255)
    body_h = (110, 176, 88, 255)
    # body oval
    for y in range(32):
        for x in range(18, 96):
            dx = (x - 56) / 40
            dy = (y - 18) / 12
            if dx * dx + dy * dy < 1:
                c = body_h if dy < -0.2 else (body_s if dy > 0.45 else body)
                if n01(x, y, 2) > 0.85:
                    c = mix(c, body_s, 0.3)
                p.pset(x, y, c)
    # neck + head left
    for i in range(18):
        y = 14 + i // 3
        x = 18 - i
        p.rect(x, y, 4, 5, body)
        p.pset(x, y, body_h)
    p.rect(1, 22, 8, 6, body)
    p.pset(2, 24, (20, 20, 24, 255))  # closed eye
    p.pset(3, 24, (20, 20, 24, 255))
    p.hline(2, 26, 4, body_s)  # smile-sleep
    # tail
    for i in range(16):
        p.rect(90 + i, 16 + i // 4, 4, 6 - i // 4, body if i < 10 else body_s)
    # plates
    for x in range(28, 88, 10):
        p.pset(x, 8, body_s)
        p.pset(x + 1, 7, body_s)
        p.pset(x, 9, body)
    p.outline(OUT)
    p.save(SPR / "sauropod.png")


def enemy_sprite(kind: str, frame: int) -> Pix:
    p = Pix(24, 16)
    f = frame % 4
    if kind == "raptor":
        body = (80, 120, 52, 255)
        p.rect(6, 6, 12, 6, body)
        p.rect(16, 4, 6, 5, body)  # head
        p.pset(20, 5, (20, 16, 12, 255))
        p.rect(17, 3, 4, 2, (60, 90, 40, 255))
        leg = 0 if f % 2 == 0 else 2
        p.vline(8, 12, 3 + (1 - leg), (40, 32, 24, 255))
        p.vline(14, 12, 3 + leg, (40, 32, 24, 255))
        p.rect(4, 7, 3, 2, (70, 100, 40, 255))  # tail
        p.pset(3, 8, (70, 100, 40, 255))
    elif kind == "ptero":
        body = (92, 64, 48, 255)
        p.rect(9, 7, 6, 4, body)
        wing = 4 + (f % 2) * 2
        p.hline(1, 8 - (f % 2), 8, body)
        p.hline(15, 8 - (f % 2), 8, body)
        p.pset(2, 8 - (f % 2) - 1, (70, 48, 36, 255))
        p.pset(21, 8 - (f % 2) - 1, (70, 48, 36, 255))
        p.pset(15, 8, (20, 16, 12, 255))
    elif kind == "scarab":
        body = (36, 80, 48, 255)
        p.rect(6, 5, 12, 8, body)
        p.pset(8, 7, (220, 180, 48, 255))
        p.pset(15, 7, (220, 180, 48, 255))
        for i in range(3):
            y = 8 + (f % 2)
            p.pset(5, y + i, (20, 20, 16, 255))
            p.pset(18, y + i, (20, 20, 16, 255))
    elif kind == "snake":
        c = (48, 140, 72, 255)
        for i in range(10):
            p.pset(4 + i, 8 + int(math.sin((i + f) * 0.8) * 2), c)
            p.pset(4 + i, 9 + int(math.sin((i + f) * 0.8) * 2), (28, 90, 48, 255))
        p.rect(14, 6, 5, 5, c)
        p.pset(18, 7, (20, 16, 12, 255))
    elif kind == "ghost":
        c = (186, 196, 210, 180)
        p.circle(12, 7, 6, (186, 196, 210, 220))
        for i in range(5):
            p.pset(6 + i * 3, 13 + (f + i) % 2, c)
        p.pset(9, 6, (20, 20, 28, 255))
        p.pset(14, 6, (20, 20, 28, 255))
    elif kind == "guard":
        p.rect(8, 4, 8, 8, (80, 84, 96, 255))
        p.rect(9, 2, 6, 4, (140, 120, 64, 255))  # helm
        p.rect(9, 12, 3, 4, (50, 50, 58, 255))
        p.rect(13, 12 + f % 2, 3, 4, (50, 50, 58, 255))
        p.vline(17, 4, 10, (180, 180, 190, 255))  # spear
    elif kind == "cog":
        p.circle(12, 8, 6, (140, 96, 48, 255))
        p.circle(12, 8, 2, (40, 40, 44, 255))
        for a in range(8):
            ang = a * math.pi / 4 + f * 0.2
            p.pset(12 + int(math.cos(ang) * 7), 8 + int(math.sin(ang) * 6), (180, 120, 56, 255))
    elif kind == "spark":
        c = TEAL if f % 2 == 0 else (255, 200, 80, 255)
        p.pset(12, 8, c)
        p.pset(11, 8, c)
        p.pset(13, 8, c)
        p.pset(12, 7, c)
        p.pset(12, 9, c)
        p.pset(10, 6, mix(c, (255, 255, 255), 0.5))
    elif kind == "rat":
        p.rect(6, 8, 12, 5, (90, 80, 72, 255))
        p.rect(16, 7, 5, 4, (90, 80, 72, 255))
        p.pset(20, 8, (20, 16, 12, 255))
        p.pset(4, 10, (120, 100, 90, 255))
        p.vline(8, 13, 2, (40, 32, 28, 255))
        p.vline(14, 13, 2 + f % 2, (40, 32, 28, 255))
    elif kind == "pigeon":
        p.rect(8, 8, 8, 4, (140, 140, 148, 255))
        p.rect(14, 7, 4, 3, (160, 160, 150, 255))
        p.pset(17, 8, (220, 140, 40, 255))
        p.hline(4, 8 - f % 2, 6, (120, 120, 128, 255))
    elif kind == "drone":
        p.circle(12, 7, 6, (72, 48, 110, 255))
        p.pset(12, 7, (220, 32, 48, 255))
        p.pset(11, 7, (255, 80, 80, 255))
        p.pset(13, 7, (255, 80, 80, 255))
        p.pset(6, 7, TEAL)
        p.pset(18, 7, TEAL)
        # searchlight
        if f % 2 == 0:
            p.pset(12, 12, (80, 220, 230, 120))
            p.pset(11, 13, (80, 220, 230, 80))
            p.pset(13, 13, (80, 220, 230, 80))
    else:  # crawler
        p.rect(4, 8, 16, 5, (40, 48, 80, 255))
        p.hline(4, 8, 16, TEAL)
        p.pset(18, 10, (236, 48, 160, 255))
        p.vline(7, 13, 2, TEAL)
        p.vline(16, 13, 2 + f % 2, TEAL)
    p.outline(OUT)
    return p


ENEMY_KINDS = [
    "raptor", "ptero", "scarab", "snake", "ghost", "guard",
    "cog", "spark", "rat", "pigeon", "drone", "crawler",
]


def make_enemies():
    sheet = Pix(96, 16 * 12)  # 4 frames * 24 wide, 12 kinds
    for i, k in enumerate(ENEMY_KINDS):
        for f in range(4):
            sheet.blit(enemy_sprite(k, f), f * 24, i * 16)
    sheet.save(SPR / "enemies.png")


def make_ui():
    # buttons, hearts, digits, panel
    p = Pix(256, 128)
    # jump button 48x48 at 0,0
    for y in range(48):
        for x in range(48):
            dx, dy = x - 24, y - 24
            d = math.sqrt(dx * dx + dy * dy)
            if d < 22:
                p.pset(x, y, (28, 34, 48, 200))
            if 19 < d < 22:
                p.pset(x, y, TEAL)
            if d < 18:
                p.pset(x, y, (22, 28, 40, 220))
    # chevron up
    for i in range(8):
        p.hline(24 - i, 18 + i, i * 2 + 1, TEAL_H)
    p.rect(22, 24, 4, 10, TEAL)

    # left button
    bx = 56
    for y in range(40):
        for x in range(40):
            p.pset(bx + x, y + 4, (28, 34, 48, 200) if 2 < x < 38 and 2 < y < 38 else (0, 0, 0, 0))
        p.hline(bx + 2, 4, 36, TEAL)
        p.hline(bx + 2, 42, 36, TEAL)
    for i in range(8):
        p.vline(bx + 24 - i, 16 + i, 16 - i * 2, TEAL_H)

    # right button
    bx = 104
    for y in range(40):
        for x in range(40):
            p.pset(bx + x, y + 4, (28, 34, 48, 200) if 2 < x < 38 and 2 < y < 38 else (0, 0, 0, 0))
        p.hline(bx + 2, 4, 36, TEAL)
        p.hline(bx + 2, 42, 36, TEAL)
    for i in range(8):
        p.vline(bx + 16 + i, 16 + i, 16 - i * 2, TEAL_H)

    # heart 16x16 at 160,0
    heart = Pix(16, 16)
    for (x, y) in [
        (3, 3), (4, 3), (5, 3), (9, 3), (10, 3), (11, 3),
        (2, 4), (3, 4), (4, 4), (5, 4), (6, 4), (8, 4), (9, 4), (10, 4), (11, 4), (12, 4),
        (2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (7, 5), (8, 5), (9, 5), (10, 5), (11, 5), (12, 5),
        (3, 6), (4, 6), (5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (10, 6), (11, 6),
        (4, 7), (5, 7), (6, 7), (7, 7), (8, 7), (9, 7), (10, 7),
        (5, 8), (6, 8), (7, 8), (8, 8), (9, 8),
        (6, 9), (7, 9), (8, 9),
        (7, 10),
    ]:
        heart.pset(x, y, (220, 48, 64, 255))
    heart.pset(4, 4, (255, 160, 160, 255))
    heart.outline(OUT)
    p.blit(heart, 160, 0)
    # empty heart
    eh = Pix(16, 16)
    for y in range(16):
        for x in range(16):
            c = heart.pget(x, y)
            if c[3] > 0:
                eh.pset(x, y, (40, 36, 44, 255) if c[0] > 100 else OUT)
    p.blit(eh, 176, 0)

    # digits 0-9, 8x10 at y=56
    DIG = [
        "111101101101111",  # 0 3x5 packed... we'll draw 5x7
    ]
    font5 = {
        "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
        "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
        "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
        "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
        "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
        "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
        "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
        "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
        "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
        "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
        "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
        "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
        "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
        "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
        "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
        "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
        "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
        "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
        "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
        "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
        "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
        "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
        "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
        "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
        "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
        "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
        "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
        "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
        "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
        "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
        "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
        "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
        "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
        "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
        "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
        "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
        " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
        ".": ["00000", "00000", "00000", "00000", "00000", "00100", "00100"],
        ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
        "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
        "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
        "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
        "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
        "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    }
    chars = "".join(font5.keys())
    # store font as image: 16 cols x rows of 6x8 cells
    fp = Pix(16 * 6, 8 * 8)
    items = list(font5.items())
    for i, (ch, rows) in enumerate(items):
        cx, cy = (i % 16) * 6, (i // 16) * 8
        for y, row in enumerate(rows):
            for x, bit in enumerate(row):
                if bit == "1":
                    fp.pset(cx + x, cy + y, (236, 236, 240, 255))
    fp.save(SPR / "font.png")
    with open(SPR / "font.txt", "w") as f:
        f.write("".join(ch for ch, _ in items))

    p.save(SPR / "ui.png")


def make_moving_platform():
    sheet = Pix(64, 16)
    for era_i, era in enumerate(("pre", "fut")):
        pal = PAL[era]
        p = Pix(32, 8)
        p.rect(0, 0, 32, 8, pal["fill"])
        p.hline(0, 0, 32, pal["top2"] if era != "fut" else pal["accent"])
        p.hline(0, 1, 32, pal["top"])
        p.hline(0, 7, 32, pal["edge"])
        if era == "fut":
            p.pset(4, 4, TEAL)
            p.pset(27, 4, TEAL)
        sheet.blit(p, 0, era_i * 8)
    # generic 32x8
    pal = PAL["ind"]
    p = Pix(32, 8)
    p.rect(0, 0, 32, 8, pal["fill"])
    p.hline(0, 0, 32, pal["top2"])
    p.hline(0, 7, 32, pal["edge"])
    p.save(SPR / "mover.png")


def pixel_font_preview():
    pass


def write_wav(path: Path, samples: np.ndarray, rate=22050):
    samples = np.clip(samples, -1.0, 1.0)
    data = (samples * 32767).astype(np.int16)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


def env(t, a=0.01, d=0.08, s=0.6, r=0.1, total=None):
    if total is None:
        total = t[-1] if len(t) else 0.2
    out = np.zeros_like(t)
    for i, x in enumerate(t):
        if x < a:
            out[i] = x / max(a, 1e-6)
        elif x < a + d:
            out[i] = 1.0 - (1.0 - s) * ((x - a) / max(d, 1e-6))
        elif x < total - r:
            out[i] = s
        else:
            out[i] = s * max(0.0, (total - x) / max(r, 1e-6))
    return out


def tone(freq, dur, rate=22050, kind="square", vol=0.3):
    n = int(dur * rate)
    t = np.linspace(0, dur, n, endpoint=False)
    ph = 2 * np.pi * freq * t
    if kind == "square":
        wave_ = np.sign(np.sin(ph))
    elif kind == "tri":
        wave_ = 2 * np.abs(2 * (t * freq - np.floor(t * freq + 0.5))) - 1
    elif kind == "noise":
        wave_ = np.random.default_rng(int(freq)).uniform(-1, 1, n)
    else:
        wave_ = np.sin(ph)
    return wave_ * vol * env(t, total=dur)


def make_sfx():
    rate = 22050
    # jump
    n = int(0.14 * rate)
    t = np.linspace(0, 0.14, n, endpoint=False)
    freq = 280 + 420 * t / 0.14
    sig = np.sign(np.sin(2 * np.pi * np.cumsum(freq) / rate)) * 0.28 * env(t, 0.005, 0.04, 0.4, 0.06, 0.14)
    write_wav(SFX / "jump.wav", sig, rate)

    # collect
    parts = []
    for f in (523, 659, 784, 1046):
        parts.append(tone(f, 0.07, rate, "square", 0.22))
    sig = np.concatenate(parts)
    write_wav(SFX / "collect.wav", sig, rate)

    # death
    n = int(0.35 * rate)
    t = np.linspace(0, 0.35, n, endpoint=False)
    freq = 220 - 160 * t / 0.35
    sig = np.sign(np.sin(2 * np.pi * np.cumsum(freq) / rate)) * 0.3
    sig += np.random.default_rng(3).uniform(-0.15, 0.15, n)
    sig *= env(t, 0.01, 0.05, 0.7, 0.15, 0.35)
    write_wav(SFX / "death.wav", sig, rate)

    # gate open
    parts = [tone(f, 0.12, rate, "tri", 0.2) for f in (262, 330, 392, 523, 659)]
    sig = np.zeros(int(0.5 * rate))
    pos = 0
    for p in parts:
        sig[pos : pos + len(p)] += p
        pos += int(0.07 * rate)
    write_wav(SFX / "gate.wav", sig, rate)

    # land
    sig = tone(90, 0.08, rate, "tri", 0.25) + tone(40, 0.08, rate, "noise", 0.08)
    write_wav(SFX / "land.wav", sig[: int(0.08 * rate)], rate)

    # ui
    write_wav(SFX / "ui.wav", tone(660, 0.05, rate, "square", 0.18) + tone(990, 0.05, rate, "square", 0.08), rate)

    # crumble
    write_wav(SFX / "crumble.wav", tone(70, 0.2, rate, "noise", 0.2) + tone(110, 0.2, rate, "tri", 0.1), rate)


def melody_loop(seed: int, scale, bass_note, bpm=110, bars=4, kind="square"):
    rng = np.random.default_rng(seed)
    rate = 22050
    beat = 60.0 / bpm
    total = bars * 4 * beat
    n = int(total * rate)
    sig = np.zeros(n)
    # bass
    for i in range(bars * 2):
        dur = beat * 2
        freq = bass_note * (0.5 if i % 2 == 0 else 1)
        tone_ = tone(freq, dur * 0.9, rate, "tri", 0.12)
        start = int(i * dur * rate)
        end = min(n, start + len(tone_))
        sig[start:end] += tone_[: end - start]
    # melody
    pos_b = 0
    for i in range(bars * 4):
        note = scale[int(rng.integers(0, len(scale)))]
        dur = beat * (0.5 if rng.random() > 0.3 else 1.0)
        if rng.random() > 0.15:
            tone_ = tone(note, min(dur * 0.85, 0.35), rate, kind, 0.10)
            start = int(pos_b * rate)
            end = min(n, start + len(tone_))
            sig[start:end] += tone_[: end - start]
        pos_b += beat * 0.5
    # hat
    for i in range(bars * 8):
        if i % 2 == 1:
            tone_ = tone(2000, 0.03, rate, "noise", 0.04)
            start = int(i * beat * 0.5 * rate)
            end = min(n, start + len(tone_))
            sig[start:end] += tone_[: end - start]
    return sig


def make_music():
    # distinctive short loops per era
    scales = {
        "pre": [196, 220, 261, 293, 330, 392],  # minor-ish pentatonic low
        "anc": [261, 294, 330, 349, 392, 440],
        "med": [196, 233, 261, 311, 349, 392],
        "ind": [110, 146, 164, 196, 220, 246],
        "now": [220, 246, 277, 329, 369, 440],
        "fut": [277, 329, 370, 415, 493, 554],
        "title": [196, 247, 294, 330, 392, 494],
    }
    bass = {"pre": 98, "anc": 130, "med": 98, "ind": 73, "now": 110, "fut": 138, "title": 98}
    kinds = {"pre": "tri", "anc": "tri", "med": "square", "ind": "square", "now": "square", "fut": "square", "title": "tri"}
    bpms = {"pre": 92, "anc": 100, "med": 108, "ind": 124, "now": 118, "fut": 132, "title": 96}
    for name in ["pre", "anc", "med", "ind", "now", "fut", "title"]:
        sig = melody_loop(hash(name) & 0xFFFF, scales[name], bass[name], bpms[name], 4, kinds[name])
        write_wav(MUS / f"{name}.wav", sig * 0.85)


def make_icons():
    src = ART / "icon_source.png"
    im = Image.open(src).convert("RGBA")
    # If no alpha, keep pixels
    # Scale to adaptive foreground 432x432 with padding (safe zone)
    # Use generated circular icon, place in center of 432 with 18% padding
    gen = ART / "icon_generated.png"
    if gen.exists():
        g = Image.open(gen).convert("RGBA")
        arr = np.array(g)
        # treat near-black corners as transparent for foreground
        r, gg, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
        dark = (r < 18) & (gg < 18) & (b < 18)
        arr[dark, 3] = 0
        g = Image.fromarray(arr, "RGBA")
        # crop to content
        a = arr[:, :, 3]
        ys, xs = np.where(a > 10)
        if len(xs):
            g = g.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        im = g

    def fit_square(img, size, pad_ratio=0.18):
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        inner = int(size * (1 - pad_ratio * 2))
        scaled = img.copy()
        scaled.thumbnail((inner, inner), Image.Resampling.LANCZOS)
        x = (size - scaled.size[0]) // 2
        y = (size - scaled.size[1]) // 2
        canvas.paste(scaled, (x, y), scaled)
        return canvas

    fg432 = fit_square(im, 432, 0.12)
    bg = Image.new("RGBA", (432, 432), (8, 6, 12, 255))

    # densities
    dens = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    legacy = fit_square(im, 512, 0.04)
    # composite on black for legacy
    leg_bg = Image.new("RGBA", (512, 512), (8, 6, 12, 255))
    leg_bg.alpha_composite(legacy)

    for folder, size in dens.items():
        d = ANDROID_RES / folder
        d.mkdir(parents=True, exist_ok=True)
        leg_bg.resize((size, size), Image.Resampling.LANCZOS).save(d / "ic_launcher.png")
        leg_bg.resize((size, size), Image.Resampling.LANCZOS).save(d / "ic_launcher_round.png")

    anydpi = ANDROID_RES / "mipmap-anydpi-v26"
    anydpi.mkdir(parents=True, exist_ok=True)
    (ANDROID_RES / "drawable").mkdir(parents=True, exist_ok=True)
    fg432.save(ANDROID_RES / "drawable" / "ic_launcher_foreground.png")
    bg.save(ANDROID_RES / "drawable" / "ic_launcher_background.png")
    # play store 512
    (ROOT / "store").mkdir(exist_ok=True)
    leg_bg.resize((512, 512), Image.Resampling.LANCZOS).save(ROOT / "store" / "icon_512.png")
    # feature graphic 1024x500 placeholder from split art
    feat = Image.new("RGB", (1024, 500), (8, 6, 12))
    left = Image.open(ART / "ref_prehistoric.png").convert("RGB")
    right = Image.open(ART / "ref_future.png").convert("RGB")
    left = left.resize((512, 500), Image.Resampling.LANCZOS)
    right = right.resize((512, 500), Image.Resampling.LANCZOS)
    feat.paste(left, (0, 0))
    feat.paste(right, (512, 0))
    logo = Image.open(ART / "logo.png").convert("RGBA")
    logo.thumbnail((700, 180), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", feat.size, (0, 0, 0, 0))
    overlay.paste(logo, ((1024 - logo.size[0]) // 2, 160), logo)
    Image.alpha_composite(feat.convert("RGBA"), overlay).convert("RGB").save(ROOT / "store" / "feature_graphic_1024x500.png")


def make_era_thumbs():
    mapping = {
        "pre": ART / "ref_prehistoric.png",
        "fut": ART / "ref_future.png",
        "anc": ART / "tileset_ancient_hires.png",
        "med": ART / "tileset_medieval_hires.png",
        "ind": ART / "tileset_industrial_hires.png",
        "now": ART / "tileset_present_hires.png",
    }
    sheet = Pix(96 * 6, 56)
    for i, era in enumerate(ERAS):
        src = mapping[era]
        im = Image.open(src).convert("RGB").resize((96, 56), Image.Resampling.BOX)
        arr = np.array(im)
        arr = (arr // 16) * 16
        p = Pix(96, 56)
        p.px[:, :, :3] = arr
        p.px[:, :, 3] = 255
        # teal frame
        p.hline(0, 0, 96, TEAL)
        p.hline(0, 55, 96, TEAL)
        p.vline(0, 0, 56, TEAL)
        p.vline(95, 0, 56, TEAL)
        sheet.blit(p, i * 96, 0)
    sheet.save(SPR / "era_thumbs.png")

    # title bg: split pre/future darkened
    pre = Image.open(ART / "ref_prehistoric.png").convert("RGB").resize((240, 270), Image.Resampling.LANCZOS)
    fut = Image.open(ART / "ref_future.png").convert("RGB").resize((240, 270), Image.Resampling.LANCZOS)
    title = Image.new("RGB", (480, 270))
    title.paste(pre, (0, 0))
    title.paste(fut, (240, 0))
    # darken
    title = ImageEnhance.Brightness(title).enhance(0.35)
    title = ImageEnhance.Color(title).enhance(0.85)
    # center beam
    d = ImageDraw.Draw(title, "RGBA") if False else ImageDraw.Draw(title)
    for x in range(236, 244):
        d.line([(x, 0), (x, 269)], fill=(50, 220, 236))
    title.convert("RGBA").save(SPR / "title_bg.png")

    # portrait cropped
    port = Image.open(ART / "rook_portrait.png").convert("RGBA")
    port.resize((160, 200), Image.Resampling.LANCZOS).save(SPR / "portrait.png")
    Image.open(ART / "logo.png").convert("RGBA").resize((280, 80), Image.Resampling.LANCZOS).save(SPR / "logo.png")


def main():
    print("tiles...")
    make_tiles()
    print("rook...")
    make_rook()
    print("relics/gate/dino...")
    make_relics()
    make_gate()
    make_sauropod()
    print("enemies/ui...")
    make_enemies()
    make_ui()
    make_moving_platform()
    print("thumbs...")
    make_era_thumbs()
    print("audio...")
    make_sfx()
    make_music()
    print("icons...")
    make_icons()
    print("done")
    for p in sorted(SPR.glob("*")):
        print(" ", p.name, p.stat().st_size)


if __name__ == "__main__":
    main()
