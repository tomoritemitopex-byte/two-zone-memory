"""Property tests: staleness deadline, refresh rules, capacity, unknowns."""
from __future__ import annotations

import unittest

from two_zone_memory import (
    IonRegistry,
    IonState,
    MemoryError_,
    RegistryParams,
    check_ops,
)


def registry(**kwargs) -> IonRegistry:
    return IonRegistry(RegistryParams(**kwargs))


class TestParking(unittest.TestCase):
    def test_park_and_usable(self):
        r = registry()
        r.park("i1", now=0.0)
        self.assertEqual(r.usability("i1", 1.0), IonState.FRESH)

    def test_double_park_refused(self):
        r = registry()
        r.park("i1", now=0.0)
        with self.assertRaises(MemoryError_):
            r.park("i1", now=1.0)

    def test_unknown_ion_refused(self):
        r = registry()
        with self.assertRaises(MemoryError_):
            r.usability("ghost", 0.0)

    def test_unknown_ion_cannot_be_parked_by_moving(self):
        r = registry()
        with self.assertRaises(MemoryError_):
            r.move("ghost", now=0.0)

    def test_capacity_enforced(self):
        r = registry(memory_capacity=2)
        r.park("a", 0.0)
        r.park("b", 0.0)
        with self.assertRaises(MemoryError_):
            r.park("c", 0.0)

    def test_move_frees_capacity(self):
        r = registry(memory_capacity=2)
        r.park("a", 0.0)
        r.park("b", 0.0)
        r.move("a", 1.0, zone="logic")
        r.park("c", 1.0)
        self.assertEqual(r.memory_load(), 2)

    def test_move_to_same_zone_refused(self):
        r = registry()
        r.park("a", 0.0)
        with self.assertRaises(MemoryError_):
            r.move("a", 1.0)

    def test_bad_params_refused(self):
        with self.assertRaises(MemoryError_):
            registry(memory_capacity=0)
        with self.assertRaises(MemoryError_):
            registry(coherence_budget_s=0)


class TestStaleness(unittest.TestCase):
    def test_within_budget_fresh(self):
        r = registry(coherence_budget_s=60.0)
        r.park("a", 0.0)
        self.assertEqual(r.usability("a", 60.0), IonState.FRESH)

    def test_past_budget_stale(self):
        r = registry(coherence_budget_s=60.0)
        r.park("a", 0.0)
        self.assertEqual(r.usability("a", 60.1), IonState.STALE)

    def test_stale_refused_in_check_ops(self):
        r = registry(coherence_budget_s=60.0)
        r.park("a", 0.0)
        refusals = check_ops(r, ["a"], 61.0)
        self.assertEqual(len(refusals), 1)
        self.assertIn("STALE_STATE", refusals[0])

    def test_refresh_earns_back(self):
        r = registry(coherence_budget_s=60.0)
        r.park("a", 0.0)
        r.usability("a", 70.0)
        r.refresh("a", 70.0)
        self.assertEqual(r.usability("a", 80.0), IonState.FRESH)

    def test_refresh_restarts_clock_not_extends(self):
        r = registry(coherence_budget_s=60.0)
        r.park("a", 0.0)
        r.refresh("a", 100.0)
        self.assertEqual(r.usability("a", 160.0), IonState.FRESH)
        self.assertEqual(r.usability("a", 160.1), IonState.STALE)

    def test_non_memory_zone_never_stales(self):
        r = registry(coherence_budget_s=60.0)
        r.park("a", 0.0)
        r.move("a", 1.0, zone="logic")
        self.assertEqual(r.usability("a", 10_000.0), IonState.FRESH)

    def test_refresh_only_memory_resident(self):
        r = registry()
        r.park("a", 0.0)
        r.move("a", 1.0, zone="logic")
        with self.assertRaises(MemoryError_):
            r.refresh("a", 2.0)

    def test_move_resets_clock(self):
        r = registry(coherence_budget_s=60.0)
        r.park("a", 0.0)
        r.move("a", 100.0, zone="logic")
        r.move("a", 100.1)
        self.assertEqual(r.usability("a", 160.0), IonState.FRESH)

    def test_check_ops_unknown_ion_refused(self):
        r = registry()
        refusals = check_ops(r, ["ghost"], 0.0)
        self.assertEqual(len(refusals), 1)
        self.assertIn("unknown", refusals[0])


if __name__ == "__main__":
    unittest.main()
