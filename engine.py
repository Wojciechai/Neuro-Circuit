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


def simulate(weights, frames=330, course=0, capture=False, start=0.0):
    n = len(weights)
    axis = np.arange(-410, 411)
    grid = road(axis[None, :], axis[:, None], course)
    x = np.full(n, radius(start, course) * np.cos(start))
    y = np.full(n, radius(start, course) * np.sin(start))
    angle = np.full(n, start + np.pi / 2)
    speed = np.full(n, 3.0)
    active = np.ones(n, dtype=bool)
    progress = np.zeros(n)
    history = []
    for _ in range(frames):
        ix = np.flatnonzero(active)
        if not len(ix):
            break
        rays = angle[ix, None] + ANGLES
        u = x[ix, None, None] + np.cos(rays)[:, :, None] * STEPS
        v = y[ix, None, None] + np.sin(rays)[:, :, None] * STEPS
        inside = grid[np.rint(v).astype(int) + 410, np.rint(u).astype(int) + 410]
        lengths = np.logical_and.accumulate(inside, axis=2).sum(2) * 6
        obs = np.column_stack((lengths / 126, speed[ix] / 6))
        steer, throttle = drive(weights[ix], obs).T
        if capture:
            history.append(
                (
                    x.copy(),
                    y.copy(),
                    angle.copy(),
                    speed.copy(),
                    active.copy(),
                    progress.copy(),
                    ix,
                    lengths,
                )
            )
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
    return progress / (2 * np.pi), history


def evolve(seed=0, generations=40, population=72, courses=(0,)):
    if population < 8 or generations < 1 or not courses:
        raise ValueError("Need at least 8 drivers, a generation and a course")
    rng = np.random.default_rng(seed)
    pop = rng.normal(0, 0.6, (population, PARAMS))
    champions, scores = [], []
    for g in range(generations):
        score = np.minimum.reduce([simulate(pop, course=c)[0] for c in courses])
        order = np.argsort(-score)
        elite = pop[order[:8]]
        champions.append(elite[0].copy())
        scores.append(score[order[0]])
        # Keep the best genomes unchanged. Vary mutation strength among offspring.
        children = elite[rng.integers(len(elite), size=population - 8)]
        sigma = rng.choice([0.025, 0.07, 0.17, 0.32], size=(len(children), 1))
        pop = np.vstack((elite, children + rng.normal(size=children.shape) * sigma))
        if g % 5 == 0:
            print(f"Generation {g + 1}: {scores[-1]:.3f} laps")
    return np.array(champions), np.array(scores)


if __name__ == "__main__":
    drivers, scores = evolve()
    dual, worst = evolve(courses=(0, 1.2))
    np.savez(MODEL, drivers=drivers, scores=scores, dual=dual, worst=worst)
    for name, course in zip("ABC", (0, 1.2, -1.2)):
        print(name, simulate(np.stack([drivers[-1], dual[-1]]), course=course)[0])
