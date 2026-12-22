import unittest

import numpy as np

from engine import MODEL, PARAMS, evolve, simulate


class RaceTest(unittest.TestCase):
    def test_baseline(self):
        laps, frames = simulate(np.zeros((1, PARAMS)), capture=True)
        self.assertLess(laps[0], 0.1)
        self.assertLess(len(frames), 330)

    def test_snapshot(self):
        saved = np.load(MODEL)
        self.assertTrue(np.all(np.diff(saved["scores"]) >= 0))
        result, _ = simulate(saved["drivers"][[0, -1]])
        self.assertTrue(np.allclose(result, saved["scores"][[0, -1]]))
        self.assertGreater(result[1], 1)

    def test_two_tracks(self):
        with np.load(MODEL) as data:
            drivers = data["dual"][[0, -1]]
            a, _ = simulate(drivers)
            b, _ = simulate(drivers, course=1.2)
            np.testing.assert_allclose(np.minimum(a, b), data["worst"][[0, -1]])
            self.assertGreater(b[-1], 1.0)

    def test_sensors(self):
        _, frames = simulate(np.zeros((3, PARAMS)), frames=1, capture=True)
        lengths = frames[0][-1]
        self.assertEqual(lengths.shape, (3, 5))
        self.assertTrue(np.all((lengths >= 0) & (lengths <= 126)))

    def test_repeatable(self):
        a, b = evolve(1, 2, 12)
        c, d = evolve(1, 2, 12)
        self.assertTrue(np.array_equal(a, c) and np.array_equal(b, d))
