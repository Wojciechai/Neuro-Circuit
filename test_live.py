import unittest

import numpy as np

from engine import road
from live import COURSES, LAPS, LIMIT, POPULATION, Training


class LiveTest(unittest.TestCase):
    def play_round(self, session):
        for _ in range(LIMIT):
            session.tick()
            if session.done:
                return
        self.fail("Round failed to stop")

    def test_elite_retained_and_mutants_created(self):
        session = Training()
        first = session.field.weights.copy()
        self.play_round(session)
        winner = session.field.progress.argmax()
        session.tick()
        self.assertEqual(session.generation, 2)
        self.assertEqual(session.frame, 0)
        np.testing.assert_array_equal(session.field.weights[0], first[winner])
        self.assertFalse(
            any(np.array_equal(session.field.weights[-1], w) for w in first)
        )
        self.assertTrue(session.field.active.all())

    def test_ghost_ends_at_actual_collision_and_restarts_at_lap(self):
        session = Training()
        self.assertIsNone(session.ghost)
        self.play_round(session)
        session.tick()
        ghost = session.ghost
        self.assertEqual(ghost.generation, 1)
        self.assertFalse(np.shares_memory(ghost.poses, session.path))
        self.assertFalse(road(*ghost.position(LIMIT)[:2], COURSES[session.track]))
        self.assertTrue(road(*ghost.poses[-2, :2], COURSES[session.track]))
        resets = 0
        while not session.done:
            before = session.age
            session.tick()
            if session.age == 0 and before > 0:
                resets += 1
                np.testing.assert_array_equal(
                    ghost.position(session.age), ghost.poses[0]
                )
        self.assertGreaterEqual(resets, 2)
        self.assertIsNotNone(session.best_time)
        self.assertEqual(session.record, LAPS)

    def test_clean_round_preserves_ghost_and_keeps_training(self):
        session = Training()
        for _ in range(6):
            self.play_round(session)
            ghost = session.ghost
            clean = (session.finish > 0).all()
            session.tick()
            if clean:
                self.assertIsNotNone(ghost)
                self.assertIs(ghost, session.ghost)
                self.assertEqual(session.results[-1], (LAPS, POPULATION))
                return
        self.fail("Expected a clean generation for this seed")

    def test_timeout_does_not_create_fake_crash(self):
        session = Training("A")
        session.frame = LIMIT - 1
        session.last_gain.fill(session.frame)
        session.tick()
        self.assertTrue(session.done)
        session.tick()
        self.assertIsNone(session.ghost)

    def test_no_generation_cap_or_unbounded_history(self):
        session = Training("B")
        for _ in range(56):
            session.frame = LIMIT - 1
            session.tick()
            session.tick()
        self.assertEqual(session.generation, 57)
        self.assertEqual(len(session.results), 50)
