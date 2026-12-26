import math
import unittest
from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations, permutations

from drop_model import (
    MAIN_STATS, SET_CHANCES, chance_after_runs, farm_plan, per_drop, per_run, substat_chance,
)


CRITS = ("CRIT Rate%", "CRIT DMG%")
PYRO = "Pyro DMG Bonus%"
GOBLET = "Goblet of Eonothem"
FLOWER = "Flower of Life"


def ordered_reference(main, n):
    """Independent enumeration of ordered draws with the community weights."""
    pool = dict.fromkeys(("HP", "ATK", "DEF"), 6)
    pool.update(dict.fromkeys(("HP%", "ATK%", "DEF%", "Elemental Mastery", "Energy Recharge%"), 4))
    pool.update(dict.fromkeys(CRITS, 3))
    pool.pop(main, None)
    full = defaultdict(F)
    for order in permutations(pool, n):
        p = F(1)
        remaining = sum(pool.values())
        for s in order:
            p *= F(pool[s], remaining)
            remaining -= pool[s]
        full[frozenset(order)] += p
    included = defaultdict(F)
    for stats, p in full.items():
        for size in range(n + 1):
            for requested in combinations(stats, size):
                included[frozenset(requested)] += p
    return included


class ArtifactTests(unittest.TestCase):
    def test_tables_and_set_totals(self):
        self.assertEqual(len(MAIN_STATS), 5)
        self.assertEqual(sum(map(len, MAIN_STATS.values())), 26)
        for row in MAIN_STATS.values():
            self.assertEqual(sum(row.values()), 10000)
        for name in SET_CHANCES:
            total = sum(per_drop(slot, main, set_name=name)
                        for slot, row in MAIN_STATS.items() for main in row)
            self.assertEqual(total, 1 if name == "Either Set" else F(1, 2))

    def test_named_mains(self):
        self.assertEqual(per_drop(GOBLET, "Elemental Mastery"), F(1, 400))
        self.assertEqual(per_drop(GOBLET, PYRO), F(1, 200))
        self.assertEqual(per_drop("Circlet of Logos", CRITS[0]), F(1, 100))
        self.assertEqual(per_drop("Sands of Eon", "Energy Recharge%"), F(1, 100))
        self.assertEqual(per_drop("Sands of Eon", "ATK%"), F(2666, 100000))
        self.assertEqual(per_drop(FLOWER, "HP", 3), F(8, 100))
        self.assertEqual(per_drop(FLOWER, "HP", 4), F(2, 100))

    def test_exclusion_and_count(self):
        self.assertEqual(per_drop("Circlet of Logos", CRITS[0], 4, CRITS), 0)
        self.assertEqual(per_drop(FLOWER, "HP", None, ["HP"]), 0)
        self.assertGreater(per_drop(FLOWER, "HP", None, ["HP%"]), 0)
        four = (*CRITS, "ATK%", "HP%")
        self.assertEqual(per_drop(GOBLET, PYRO, 3, four), 0)
        self.assertEqual(per_drop(GOBLET, PYRO, None, four), per_drop(GOBLET, PYRO, 4, four))
        self.assertGreater(per_drop(FLOWER, "HP", 4, ("ATK", "DEF")),
                           per_drop(FLOWER, "HP", 4, CRITS))

    def test_all_subsets_against_ordered_draws(self):
        # Nine possible exclusions plus a main stat that excludes nothing.
        for main in ("HP", "ATK", "HP%", "ATK%", "DEF%", "Energy Recharge%",
                     "Elemental Mastery", *CRITS, PYRO):
            three = ordered_reference(main, 3)
            four = ordered_reference(main, 4)
            self.assertEqual(three[frozenset()], 1)
            self.assertEqual(four[frozenset()], 1)
            for required in four:
                p3, p4 = F(4, 5) * three[required], F(1, 5) * four[required]
                self.assertEqual(substat_chance(main, 3, required), p3)
                self.assertEqual(substat_chance(main, 4, required), p4)
                self.assertEqual(substat_chance(main, None, required), p3 + p4)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            per_drop(FLOWER, "ATK")
        with self.assertRaises(ValueError):
            per_drop(FLOWER, "HP", 2)
        with self.assertRaises(ValueError):
            per_drop(FLOWER, "HP", 3, ["Invalid"])
        with self.assertRaises(ValueError):
            per_drop(FLOWER, "HP", set_name="Unknown")


class FarmingTests(unittest.TestCase):
    def test_em_goblet(self):
        plan = farm_plan(F(1, 400), 100)
        self.assertEqual(plan.run_chance, F(85187, 32000000))
        self.assertEqual(plan.expected_artifacts, 400)
        self.assertAlmostEqual(plan.expected_runs, 375.644171059)
        self.assertAlmostEqual(plan.expected_resin, 7512.883421179)
        self.assertAlmostEqual(plan.expected_days, 41.738241229)
        self.assertEqual(plan.planned_resin, 2000)
        self.assertAlmostEqual(plan.planned_days, 100 / 9)
        self.assertAlmostEqual(plan.success_chance, 0.233993284468)

    def test_pyro_goblet(self):
        plan = farm_plan(per_drop(GOBLET, PYRO, 4, CRITS), 100)
        self.assertAlmostEqual(plan.expected_runs, 14028.673587056)
        self.assertAlmostEqual(plan.success_chance, 0.00710316416)

    def test_run_distribution(self):
        p = F(1, 10)
        miss = F(935, 1000) * (1 - p) + F(65, 1000) * (1 - p)**2
        self.assertEqual(per_run(p), 1 - miss)
        for runs in (0, 1, 2, 9, 100):
            self.assertAlmostEqual(farm_plan(p, runs).success_chance, float(1 - miss**runs))
        self.assertAlmostEqual(chance_after_runs(1e-18, 10**9), 1e-9, delta=1e-18)

    def test_budget_and_boundaries(self):
        fast, slow = (farm_plan(F(1, 10), 90, b) for b in (180, 90))
        self.assertEqual(fast.expected_days * 2, slow.expected_days)
        self.assertEqual(fast.planned_days * 2, slow.planned_days)
        self.assertEqual(fast.success_chance, slow.success_chance)
        self.assertEqual(farm_plan(0, 50).expected_days, math.inf)
        self.assertEqual(farm_plan(0, 50).success_chance, 0)
        self.assertEqual(farm_plan(1, 0).success_chance, 0)
        self.assertEqual(farm_plan(1, 1).success_chance, 1)
        self.assertEqual(farm_plan(1, 1).expected_resin, 20)
        for args in [(0.5, 1, 0), (0.5, -1), (0.5, 1.5), (-1, 1), (2, 4)]:
            with self.assertRaises(ValueError):
                farm_plan(*args)
