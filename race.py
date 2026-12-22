"""Neuro Circuit desktop app. Fixed-rate physics, independent of rendering speed."""

import tkinter as tk
from time import perf_counter

from PIL import ImageTk

from display import BG, INK, MINT, PANEL, SUB, render
from live import COURSES, FPS, Training


class Session:
    def __init__(self, root):
        self.root = root
        self.training = Training()
        self.paused = False
        self.speed = 1
        self.show_ghost = True
        self.canvas = tk.Label(root, bg=BG, bd=0)
        self.canvas.pack()
        bar = tk.Frame(root, bg=BG, pady=10)
        bar.pack()

        def button(text, fn):
            w = tk.Button(
                bar,
                text=text,
                command=fn,
                relief="flat",
                bd=0,
                bg=PANEL,
                fg=INK,
                activebackground=MINT,
                activeforeground=BG,
                font=("Segoe UI", 10, "bold"),
                padx=11,
                pady=6,
                cursor="hand2",
                takefocus=False,
            )
            w.pack(side="left", padx=3)
            return w

        def title(text):
            tk.Label(bar, text=text, bg=BG, fg=SUB, font=("Segoe UI", 10)).pack(
                side="left", padx=(14, 5)
            )

        self.pause_button = button("Pauza", self.toggle)
        title("Tempo")
        self.rates = {
            v: button(f"{v}×", lambda v=v: self.set_rate(v)) for v in (1, 2, 4, 8)
        }
        title("Tor")
        self.tracks = {k: button(k, lambda k=k: self.track(k)) for k in COURSES}
        title("Widok")
        self.ghost_button = button("Duch", self.toggle_ghost)
        button("Od zera", self.reset)
        root.bind("<space>", self.toggle)
        root.bind("r", self.reset)
        root.bind("g", self.toggle_ghost)
        self.refresh()
        self.last = perf_counter()
        self.credit = 0.0
        self.update()

    def refresh(self):
        def mark(widget, selected):
            widget.configure(bg=MINT if selected else PANEL, fg=BG if selected else INK)

        for k, w in self.tracks.items():
            mark(w, k == self.training.track)
        for v, w in self.rates.items():
            mark(w, v == self.speed)
        mark(self.ghost_button, self.show_ghost)
        self.pause_button.configure(text="Wznów" if self.paused else "Pauza")
        self.paint()

    def paint(self):
        image = render(self.training, self.show_ghost, self.paused)
        self.photo = ImageTk.PhotoImage(image)
        self.canvas.configure(image=self.photo)

    def toggle(self, event=None):
        self.paused = not self.paused
        self.last = perf_counter()
        self.refresh()
        return "break"

    def toggle_ghost(self, event=None):
        self.show_ghost = not self.show_ghost
        self.refresh()

    def set_rate(self, value):
        self.speed = value
        self.refresh()

    def track(self, track):
        if track != self.training.track:
            self.restart(track)

    def reset(self, event=None):
        self.restart(self.training.track)

    def restart(self, track):
        self.training = Training(track)
        self.paused = False
        self.refresh()
        self.credit = 0
        self.last = perf_counter()

    def update(self):
        now = perf_counter()
        if not self.paused:
            self.credit += min(now - self.last, 0.12) * FPS * self.speed
            steps = int(self.credit)
            self.credit -= steps
            for _ in range(steps):
                self.training.tick()
            if steps:
                self.paint()
        self.last = now
        delay = max(1, round(1000 * (1 / FPS - (perf_counter() - now))))
        self.root.after(delay, self.update)


def app():
    root = tk.Tk()
    root.title("Neuro Circuit    /    Trening na żywo")
    root.configure(bg=BG)
    root.resizable(False, False)
    root.session = Session(root)
    return root


if __name__ == "__main__":
    app().mainloop()
