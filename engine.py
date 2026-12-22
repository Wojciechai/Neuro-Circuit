"""Centre-point cars, five ray sensors, one hidden layer, elite selection."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from pathlib import Path

import numpy as np

MODEL = Path(__file__).with_name("drivers.npz")
ANGLES = np.array([-1.15, -0.55, 0, 0.55, 1.15])
STEPS = np.arange(6, 127, 6)
WIDTH = 16
PARAMS = 6 * 8 + 8 + 8 * 2 + 2


def radius(angle, course=0):
    return (
        183
        + 32 * np.cos(3 * angle + course)
        + 22 * np.sin(2 * angle)
        + 9 * np.sin(5 * angle)
    )


def road(x, y, course=0):
    return np.abs(np.hypot(x, y) - radius(np.arctan2(y, x), course)) < WIDTH


def drive(weights, obs):
    hidden = np.tanh(
        np.einsum("ni,nij->nj", obs, weights[:, :48].reshape(-1, 6, 8))
        + weights[:, 48:56]
    )
    return np.tanh(
        np.einsum("ni,nij->nj", hidden, weights[:, 56:72].reshape(-1, 8, 2))
        + weights[:, 72:]
    )


class Field:
    """One shared physics timestep for both offline and interactive training."""

    def __init__(self, weights, course=0, start=0.0, grid=None):
        self.weights = weights
        self.course = course
        if grid is None:
            axis = np.arange(-410, 411)
            grid = road(axis[None, :], axis[:, None], course)
        self.grid = grid
        n = len(weights)
        self.x = np.full(n, radius(start, course) * np.cos(start))
        self.y = np.full(n, radius(start, course) * np.sin(start))
        self.angle = np.full(n, start + np.pi / 2)
        self.speed = np.full(n, 3.0)
        self.active = np.ones(n, dtype=bool)
        self.progress = np.zeros(n)
        self.rays = np.zeros((n, len(ANGLES)))

    def step(self):
        x, y, angle, speed = self.x, self.y, self.angle, self.speed
        active, progress = self.active, self.progress
        grid, course, weights = self.grid, self.course, self.weights
        ix = np.flatnonzero(active)
        rays = angle[ix, None] + ANGLES
        u = x[ix, None, None] + np.cos(rays)[:, :, None] * STEPS
        v = y[ix, None, None] + np.sin(rays)[:, :, None] * STEPS
        inside = grid[np.rint(v).astype(int) + 410, np.rint(u).astype(int) + 410]
        lengths = np.logical_and.accumulate(inside, axis=2).sum(2) * 6
        obs = np.column_stack((lengths / 126, speed[ix] / 6))
        steer, throttle = drive(weights[ix], obs).T
        angle[ix] += steer * 0.21
        speed[ix] = np.clip(speed[ix] + throttle * 0.32, 1.5, 6.0)
        xx = x[ix] + speed[ix] * np.cos(angle[ix])
        yy = y[ix] + speed[ix] * np.sin(angle[ix])
        # Signed angle avoids awarding points for oscillating or reversing.
        delta = np.arctan2(x[ix] * yy - y[ix] * xx, x[ix] * xx + y[ix] * yy)
        ok = road(xx, yy, course)
        progress[ix] += delta * ok
        active[ix] = ok
        x[ix], y[ix] = xx, yy
        self.rays[ix] = lengths
        return ix, lengths


def simulate(weights, frames=330, course=0, capture=False, start=0.0):
    field = Field(weights, course, start)
    history = []
    for _ in range(frames):
        if not field.active.any():
            break
        if capture:
            before = tuple(
                v.copy()
                for v in (
                    field.x,
                    field.y,
                    field.angle,
                    field.speed,
                    field.active,
                    field.progress,
                )
            )
        sensors = field.step()
        if capture:
            history.append((*before, *sensors))
    return field.progress / (2 * np.pi), history


def breed(pop, order, rng, scale=1.0):
    """Preserve eight elites, perturb each offspring at an independent scale."""
    elite = pop[order[:8]]
    children = elite[rng.integers(len(elite), size=len(pop) - 8)]
    sigma = rng.choice([0.025, 0.07, 0.17, 0.32], size=(len(children), 1))
    return np.vstack(
        (elite, children + rng.normal(size=children.shape) * sigma * scale)
    )


def evolve(seed=0, generations=40, population=72, courses=(0,)):
    if population < 8 or generations < 1 or not courses:
        raise ValueError("Need at least 8 drivers, a generation and a course")
    rng = np.random.default_rng(seed)
    pop = rng.normal(0, 0.6, (population, PARAMS))
    champions, scores = [], []
    for g in range(generations):
        score = np.minimum.reduce([simulate(pop, course=c)[0] for c in courses])
        order = np.argsort(-score)
        champions.append(pop[order[0]].copy())
        scores.append(score[order[0]])
        pop = breed(pop, order, rng)
        if g % 5 == 0:
            print(f"Generation {g + 1}: {scores[-1]:.3f} laps")
    return np.array(champions), np.array(scores)


if __name__ == "__main__":
    drivers, scores = evolve()
    dual, worst = evolve(courses=(0, 1.2))
    np.savez(MODEL, drivers=drivers, scores=scores, dual=dual, worst=worst)
    for name, course in zip("ABC", (0, 1.2, -1.2)):
        print(name, simulate(np.stack([drivers[-1], dual[-1]]), course=course)[0])
