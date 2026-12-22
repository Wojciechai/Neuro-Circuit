"""Frame renderer shared by the desktop window and headless checks."""

from functools import lru_cache
from math import cos, sin, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import ANGLES, WIDTH, radius
from live import COURSES, FPS, LAPS, POPULATION

BG = "#09141b"
PANEL = "#11242e"
INK = "#e9f4f3"
SUB = "#93acb6"
MINT = "#5ef6c6"
AMBER = "#ffb761"
RED = "#ff716e"
BLUE = "#6db3ed"


@lru_cache(maxsize=32)
def face(size, bold):
    for name in (
        ("segoeuib.ttf", "DejaVuSans-Bold.ttf")
        if bold
        else ("segoeui.ttf", "DejaVuSans.ttf")
    ):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def label(d, x, y, text, size=14, color=INK, bold=False, anchor="lm"):
    d.text((x, y), str(text), fill=color, font=face(size, bold), anchor=anchor)


def xy(x, y):
    return round(285 + 1.02 * x), round(279 + 1.02 * y)


@lru_cache(maxsize=3)
def background(track):
    scale = 3
    img = Image.new("RGB", (570 * scale, 560 * scale), BG)
    d = ImageDraw.Draw(img)
    for x in range(10, 570, 20):
        for y in range(10, 560, 20):
            d.point((x * scale, y * scale), fill="#91a2a3")
    theta = np.linspace(0, tau, 801)
    r = radius(theta, COURSES[track])

    def edge(offset):
        return list(
            zip(
                (285 + 1.02 * (r + offset) * np.cos(theta)) * scale,
                (279 + 1.02 * (r + offset) * np.sin(theta)) * scale,
            )
        )

    for k, color in [
        (WIDTH + 7, "#0e242b"),
        (WIDTH + 3, "#43606e"),
        (WIDTH, "#2b424e"),
        (-WIDTH, "#43606e"),
        (-WIDTH - 3, "#0e242b"),
        (-WIDTH - 7, BG),
    ]:
        d.polygon(edge(k), fill=color)
    for k in (WIDTH + 1.5, -WIDTH - 1.5):
        path = edge(k)
        for i in range(0, 800, 5):
            if (i // 50) % 3 == 0:
                d.line(
                    path[i : i + 6],
                    fill=("#ec8161" if i % 10 else "#e2e8de"),
                    width=2 * scale,
                )
    path = edge(0)
    for i in range(0, 800, 10):
        d.line(path[i : i + 4], fill="#76919d", width=scale)
    x, y = xy(r[0], 0)
    for j in range(8):
        for k in range(2):
            u, v = (x - 16 + 4 * j) * scale, (y - 4 + 4 * k) * scale
            d.rectangle(
                (u, v, u + 4 * scale, v + 4 * scale), fill=INK if (j + k) % 2 else BG
            )
    out = Image.new("RGB", (960, 560), BG)
    out.paste(img.resize((570, 560), Image.Resampling.LANCZOS))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((568, 14, 944, 546), radius=18, fill=PANEL)
    label(d, 24, 27, "NEURO  /  CIRCUIT", 16, INK, True)
    label(d, 540, 27, "TOR  " + track, 14, SUB, True, "rm")
    label(d, 285, 233, "GENERACJA", 13, SUB, True, "mm")
    for x, color, text in [
        (28, MINT, "Lider"),
        (140, BLUE, "Stawka"),
        (273, AMBER, "Duch"),
        (399, RED, "Wypadnięcie"),
    ]:
        d.ellipse((x, 526, x + 8, 534), fill=color)
        label(d, x + 16, 530, text, 13, SUB)
    for y in (112, 228, 341, 455):
        d.line((592, y, 920, y), fill="#28414c")
    label(d, 592, 46, "LIDER   /   OKRĄŻENIE", 13, SUB, True)
    label(d, 592, 140, "NA TORZE", 12, SUB, True)
    label(d, 767, 140, "NA MECIE", 12, SUB, True)
    label(d, 592, 251, "REKORD DYSTANSU", 12, SUB, True)
    label(d, 767, 251, "CZAS  /  3 OKR.", 12, SUB, True)
    label(d, 592, 363, "AUTA NA MECIE   /   OSTATNIE GENERACJE", 12, SUB, True)
    return out


@lru_cache(maxsize=720)
def sprite(degrees, ghost):
    img = Image.new("RGBA", (96, 96))
    d = ImageDraw.Draw(img)
    paint = (255, 176, 77, 145) if ghost else MINT
    for x in (24, 57):
        for y in (28, 59):
            d.rounded_rectangle(
                (x, y, x + 16, y + 9),
                3,
                fill="#0b1821" if not ghost else (255, 204, 120, 128),
            )
    d.rounded_rectangle(
        (17, 32, 79, 64), 9, fill=paint, outline=AMBER if ghost else INK, width=3
    )
    d.rectangle((18, 28, 23, 68), fill=paint)
    d.polygon(
        [(49, 35), (61, 39), (61, 57), (49, 61)],
        fill=(16, 34, 48, 140 if ghost else 255),
    )
    d.rectangle((72, 38, 77, 43), fill=INK)
    d.rectangle((72, 53, 77, 58), fill=INK)
    return img.rotate(-degrees, resample=Image.Resampling.BICUBIC).resize(
        (32, 32), Image.Resampling.LANCZOS
    )


def car(img, pose, ghost=False):
    x, y, a = pose
    u, v = xy(x, y)
    icon = sprite(round(float(a) * 360 / tau) % 360, ghost)
    img.paste(icon, (u - 16, v - 16), icon)


def render(t, show_ghost=True, paused=False):
    img = background(t.track).copy()
    d = ImageDraw.Draw(img)
    f = t.field
    i = t.leader
    finish = int(np.count_nonzero(t.finish))
    active = int(f.active.sum())
    label(d, 285, 274, f"{t.generation:02}", 49, INK, True, "mm")
    label(
        d,
        285,
        320,
        "PAUZA" if paused else "TRENING",
        13,
        AMBER if paused else MINT,
        True,
        "mm",
    )
    ghost = t.ghost if show_ghost else None
    if ghost:
        for x, y, _ in ghost.poses[::3]:
            u, v = xy(x, y)
            d.ellipse((u - 1, v - 1, u + 1, v + 1), fill="#aa8457")
    for j in np.flatnonzero(f.active):
        u, v = xy(f.x[j], f.y[j])
        a = f.angle[j]
        d.line(
            (u - 4 * cos(a), v - 4 * sin(a), u + 4 * cos(a), v + 4 * sin(a)),
            fill=BLUE,
            width=4,
        )
    for j in np.flatnonzero((t.crash > 0) & (t.frame - t.crash < 10)):
        x, y = xy(f.x[j], f.y[j])
        k = 2 + (t.frame - t.crash[j]) // 2
        d.ellipse((x - k, y - k, x + k, y + k), outline=RED, width=2)
    if f.active[i]:
        for a, length in zip(f.angle[i] + ANGLES, f.rays[i]):
            d.line(
                [
                    xy(f.x[i], f.y[i]),
                    xy(f.x[i] + length * cos(a), f.y[i] + length * sin(a)),
                ],
                fill="#52ae9f",
            )
    car(img, t.path[t.frame, i])
    if ghost:
        age = min(t.age, len(ghost.poses) - 1)
        tail = [xy(x, y) for x, y, _ in ghost.poses[max(0, age - 10) : age + 1]]
        if len(tail) > 1:
            d.line(tail, fill=AMBER, width=2)
        car(img, ghost.position(age), True)
        x, y = xy(*ghost.poses[-1, :2])
        for k in (-5, 5):
            d.line((x - 5, y - k, x + 5, y + k), fill=RED, width=3)
        label(
            d,
            592,
            482,
            f"DUCH   /   GENERACJA {ghost.generation}   •   OKR. {ghost.lap}",
            13,
            AMBER,
            True,
        )
        label(d, 592, 512, "Krzyżyk pokazuje miejsce wypadnięcia.", 14, INK)
    else:
        label(d, 592, 482, "DUCH", 13, AMBER, True)
        label(
            d,
            592,
            512,
            "Czekam na pierwszy wypadek." if show_ghost else "Podgląd wyłączony.",
            14,
            INK,
        )
    lap = min(LAPS, t.laps[i] + 1)
    label(d, 592, 81, f"{lap} / {LAPS}", 27, MINT, True)
    label(d, 920, 82, f"{t.frame / FPS:.1f} s", 22, INK, True, "rm")
    label(d, 592, 171, f"{active} / {POPULATION}", 23, INK, True)
    label(d, 767, 171, f"{finish} / {POPULATION}", 23, MINT, True)
    d.rounded_rectangle((592, 200, 920, 206), 3, fill="#354955")
    if active + finish:
        d.rectangle(
            (592, 200, 592 + 328 * (active + finish) / POPULATION, 206), fill=BLUE
        )
    if finish:
        d.rectangle((592, 200, 592 + 328 * finish / POPULATION, 206), fill=MINT)
    label(d, 592, 284, f"{t.record:.2f} okr.", 21, INK, True)
    label(
        d, 767, 284, f"{t.best_time / FPS:.2f} s" if t.best_time else "—", 21, INK, True
    )
    label(
        d,
        592,
        317,
        "Cel osiągnięty. Teraz liczy się czas."
        if t.best_time
        else "Cel • trzy okrążenia bez wypadnięcia",
        14,
        SUB,
    )
    d.line((592, 432, 920, 432), fill="#375362")
    if not t.results:
        label(d, 592, 404, "Trwa pierwsza próba…", 14, SUB)
    for j, (_, count) in enumerate(t.results):
        x = 592 + j * 6.55
        d.rectangle(
            (x, 432 - max(2, 46 * count / POPULATION), x + 4, 432),
            fill=MINT if count else SUB,
        )
    return img
