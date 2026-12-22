"""Online neuroevolution. One tick advances every active car by one physics step."""

from collections import deque
from dataclasses import dataclass
from math import tau

import numpy as np

from engine import PARAMS, Field, breed

FPS = 30
LAPS = 3
LIMIT = FPS * 30
POPULATION = 72
COURSES = {"A": 0.0, "B": 1.2, "C": -1.2}


@dataclass(frozen=True)
class Ghost:
    generation: int
    lap: int
    poses: np.ndarray

    def position(self, age):
        # The last pose is the actual collision, including the first off-road step.
        return self.poses[min(age, len(self.poses) - 1)]


class Training:
    def __init__(self, track="C", seed=0):
        self.track = track
        self.rng = np.random.default_rng(seed)
        self.generation = 1
        self.ghost = None
        self.record = 0.0
        self.best_time = None
        self.results = deque(maxlen=50)
        self.path = np.empty((LIMIT + 1, POPULATION, 3), dtype=np.float32)
        self._start(self.rng.normal(0, 0.6, (POPULATION, PARAMS)))

    def _start(self, weights, grid=None):
        self.field = Field(weights, COURSES[self.track], grid=grid)
        self.frame = 0
        self.finish = np.zeros(POPULATION, dtype=int)
        self.crash = np.zeros(POPULATION, dtype=int)
        self.lap_start = np.zeros(POPULATION, dtype=int)
        self.laps = np.zeros(POPULATION, dtype=int)
        self.high_water = np.zeros(POPULATION)
        self.last_gain = np.zeros(POPULATION, dtype=int)
        self.done = False
        self.leader = 0
        self._record()

    def _record(self):
        f = self.field
        self.path[self.frame] = np.column_stack((f.x, f.y, f.angle))

    @property
    def age(self):
        return self.frame - self.lap_start[self.leader]

    @property
    def best_progress(self):
        return min(LAPS, float(self.field.progress.max() / tau))

    def _next(self):
        f = self.field
        # Select the longest failed run. Replay only the lap that ended in a crash.
        failed = np.flatnonzero(self.crash)
        if failed.size:
            car = failed[f.progress[failed].argmax()]
            positions = self.path[self.lap_start[car] : self.crash[car] + 1, car].copy()
            self.ghost = Ghost(self.generation, int(self.laps[car] + 1), positions)
        # A complete run always outranks a DNF, then the fastest finisher wins.
        completed = self.finish > 0
        score = np.where(completed, LAPS + 1 - self.finish / LIMIT, f.progress / tau)
        order = np.argsort(-score, kind="stable")
        self.results.append((self.best_progress, int(completed.sum())))
        # Narrow mutations after success while keeping exploration alive.
        scale = (
            max(0.00015, 0.35 / (1 + completed.sum()) / (1 + self.generation / 10))
            if completed.any()
            else 1.0
        )
        population = breed(f.weights, order, self.rng, scale)
        self.generation += 1
        self._start(population, f.grid)

    def tick(self):
        if self.done:
            self._next()
            return
        f = self.field
        self.frame += 1
        ix, _ = f.step()
        self._record()
        crashed = ix[~f.active[ix]]
        self.crash[crashed] = self.frame
        improving = f.progress > self.high_water + 0.02
        self.high_water[improving] = f.progress[improving]
        self.last_gain[improving] = self.frame
        # A driver circling in place should not hold the next generation back.
        f.active[self.frame - self.last_gain >= 2 * FPS] = False
        crossed = f.active & (f.progress >= (self.laps + 1) * tau)
        self.laps[crossed] += 1
        finished = self.laps == LAPS
        self.lap_start[crossed & ~finished] = self.frame
        self.finish[crossed & finished] = self.frame
        f.active[finished] = False
        if finished.any():
            self.leader = int(np.where(finished, self.finish, LIMIT + 1).argmin())
            if self.best_time is None or self.frame < self.best_time:
                self.best_time = self.frame
        elif f.active.any():
            self.leader = int(np.where(f.active, f.progress, -np.inf).argmax())
        else:
            self.leader = int(f.progress.argmax())
        self.record = max(self.record, self.best_progress)
        self.done = not f.active.any() or self.frame >= LIMIT
