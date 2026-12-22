"""Replay the best driver of each generation with live sensor telemetry."""

import tkinter as tk

from engine import ANGLES, MODEL, WIDTH, np, radius, simulate

BG = "#101929"
INK = "#e3ecf7"
GREEN = "#60edbb"
GOLD = "#ffb252"


def app():
    root = tk.Tk()
    root.title("Neuro Circuit   /   Symulator jazdy")
    root.configure(bg=BG)
    data = dict(np.load(MODEL))
    drivers = data["drivers"]
    c = tk.Canvas(root, width=860, height=530, bg=BG, highlightthickness=0)
    c.pack()
    bar = tk.Frame(root, bg=BG, pady=12)
    bar.pack()
    idx = tk.IntVar(value=len(drivers))
    track = tk.StringVar(value="Tor B")
    duel = tk.BooleanVar(value=True)
    paused = False
    frame = 0
    history = []
    laps = []
    scale = 0.95

    def pt(x, y):
        return 262 + scale * x, 248 + scale * y

    def line(x, y, value, size=11, color=INK, tag="base"):
        c.create_text(
            x,
            y,
            text=value,
            fill=color,
            anchor="w",
            font=("Segoe UI", size, "bold"),
            tags=tag,
        )

    def start():
        nonlocal history, frame, paused, laps
        c.delete("all")
        frame, paused = 0, False
        course = {"Tor A": 0, "Tor B": 1.2, "Tor C": -1.2}[track.get()]
        pos = idx.get() - 1
        pair = (
            np.stack((drivers[pos], data["dual"][pos]))
            if duel.get()
            else drivers[[0, pos]]
        )
        laps, history = simulate(pair, course=course, capture=True)
        theta = np.linspace(0, 2 * np.pi, 320)
        r = radius(theta, course)

        def path(dist):
            return [
                pt(a, b) for a, b in zip(dist * np.cos(theta), dist * np.sin(theta))
            ]

        for delta, color in [
            (WIDTH + 3, "#557484"),
            (WIDTH, "#2c4056"),
            (-WIDTH, "#557484"),
            (-WIDTH - 3, BG),
        ]:
            c.create_polygon(path(r + delta), fill=color)
        c.create_line(path(r), fill="#74879a", dash=(4, 9))
        c.create_line(*pt(r[0] - WIDTH, 0), *pt(r[0] + WIDTH, 0), fill=INK, width=3)
        line(192, 225, "NEURO CIRCUIT", 14)
        line(
            190,
            252,
            track.get().upper() + ("  /  TEST" if course < 0 else ""),
            11,
            GREEN,
        )
        line(536, 45, "TELEMETRIA", 11, GREEN)
        line(536, 86, f"Generacja {pos + 1:02} / {len(drivers)}", 21)
        line(536, 130, "Trening na A" if duel.get() else "Pierwsza generacja", 12, GOLD)
        line(
            536,
            202,
            "Trening na A i B" if duel.get() else "Wybrana generacja",
            12,
            GREEN,
        )
        line(
            536,
            296,
            "Trening  /  słabszy wynik z A i B"
            if duel.get()
            else "Najlepszy wynik na torze A",
            11,
        )
        scores = data["worst" if duel.get() else "scores"]
        pts = [
            (536 + 280 * i / (len(scores) - 1), 400 - 80 * s / max(scores))
            for i, s in enumerate(scores)
        ]
        c.create_line(536, 400, 816, 400, fill="#435775")
        c.create_line(pts, width=2, fill=GREEN)
        px, py = pts[pos]
        c.create_oval(px - 4, py - 4, px + 4, py + 4, fill=INK)
        line(536, 455, "Pięć promieni mierzy wolną drogę.", 10, "#b6c8df")
        line(536, 480, "Spacja • pauza      R • restart", 10, "#b6c8df")

    def draw():
        nonlocal frame, paused
        if not paused:
            c.delete("car")
            x, y, a, speed, on, progress, ix, rays = history[frame]
            end = frame == len(history) - 1
            if end and len(history) < 330:
                on = np.zeros_like(on)
            for i, color in enumerate((GOLD, GREEN)):
                u, v = pt(x[i], y[i])
                if i == 1 and on[i]:
                    for rel, length in zip(ANGLES, rays[list(ix).index(i)]):
                        c.create_line(
                            u,
                            v,
                            *pt(
                                x[i] + length * np.cos(a[i] + rel),
                                y[i] + length * np.sin(a[i] + rel),
                            ),
                            fill="#48b99f",
                            tags="car",
                        )

                def corner(dx, dy, u=u, v=v, heading=a[i]):
                    return (
                        u + dx * np.cos(heading) - dy * np.sin(heading),
                        v + dx * np.sin(heading) + dy * np.cos(heading),
                    )

                c.create_polygon(
                    [corner(9, 0), corner(-6, -5), corner(-4, 0), corner(-6, 5)],
                    fill=color if on[i] else "#ff6d7f",
                    outline=BG,
                    tags="car",
                )
                value = laps[i] if end else progress[i] / (2 * np.pi)
                line(
                    536,
                    162 + 72 * i,
                    f"{value:.2f} okr.   /   "
                    + (f"v {speed[i]:.1f}" if on[i] else "poza torem"),
                    15,
                    INK,
                    "car",
                )
            line(22, 503, f"Krok {frame + 1} / 330", 10, "#b6c8df", "car")
            if frame + 1 < len(history):
                frame += 1
            else:
                paused = True
                line(536, 267, "Koniec próby • R ponawia", 10, GOLD, "car")
        root.after(32, draw)

    def toggle(*_):
        nonlocal paused
        paused = not paused

    tk.Label(bar, text="Generacja", bg=BG, fg=INK).pack(side="left")
    slider = tk.Scale(
        bar,
        from_=1,
        to=len(drivers),
        orient="horizontal",
        variable=idx,
        bg=BG,
        fg=INK,
        troughcolor="#385064",
        highlightthickness=0,
        length=142,
    )
    slider.pack(side="left", padx=12)
    slider.bind("<ButtonRelease-1>", lambda e: root.after_idle(start))
    slider.bind("<KeyRelease>", lambda e: root.after_idle(start))
    tk.OptionMenu(
        bar, track, "Tor A", "Tor B", "Tor C", command=lambda _: start()
    ).pack(side="left")
    tk.Checkbutton(
        bar,
        text="Dwa treningi",
        variable=duel,
        command=start,
        bg=BG,
        fg=INK,
        selectcolor=BG,
    ).pack(side="left", padx=10)
    for label, fn in [("Pauza / graj", toggle), ("Od początku", start)]:
        tk.Button(bar, text=label, command=fn, bg=GREEN, relief="flat", padx=12).pack(
            side="left", padx=5
        )
    root.bind("r", lambda e: start())
    root.bind("<space>", toggle)
    start()
    draw()
    return root


if __name__ == "__main__":
    app().mainloop()
