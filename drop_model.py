"""5-star artifacts at +0 in a max-level Domain of Blessing.

Sources, assumptions and worked examples: docs/TECHNICAL_REFERENCE.md.
"""
import math
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache


# KQM main stat frequencies, in basis points. Keep the original menu order.
MAIN_STATS = {
    "Flower of Life": {"HP": 10000},
    "Plume of Death": {"ATK": 10000},
    "Sands of Eon": {
        "HP%": 2668, "ATK%": 2666, "DEF%": 2666,
        "Energy Recharge%": 1000, "Elemental Mastery": 1000,
    },
    "Goblet of Eonothem": {
        "ATK%": 1925, "HP%": 1925, "DEF%": 1900, "Elemental Mastery": 250,
        **{f"{kind} DMG Bonus%": 500 for kind in (
            "Physical", "Pyro", "Cryo", "Hydro", "Anemo", "Electro", "Geo", "Dendro"
        )},
    },
    "Circlet of Logos": {
        "ATK%": 2200, "HP%": 2200, "DEF%": 2200, "CRIT Rate%": 1000,
        "CRIT DMG%": 1000, "Healing Bonus%": 1000, "Elemental Mastery": 400,
    },
}
SUBSTAT_WEIGHTS = {
    "ATK": 6, "ATK%": 4, "DEF": 6, "DEF%": 4, "HP": 6, "HP%": 4,
    "CRIT Rate%": 3, "CRIT DMG%": 3, "Elemental Mastery": 4, "Energy Recharge%": 4,
}
SET_CHANCES = {"Set 1": Fraction(1, 2), "Set 2": Fraction(1, 2), "Either Set": Fraction(1)}
PIECE_CHANCE = Fraction(1, 5)
START_CHANCES = {3: Fraction(4, 5), 4: Fraction(1, 5)}
SECOND_DROP_CHANCE = Fraction(65, 1000)
RESIN_PER_RUN = 20
DEFAULT_DAILY_RESIN = 180


@lru_cache(maxsize=None)
def _distribution(excluded, draws):
    """Combine paths reaching the same unordered set after each weighted draw."""
    if draws == 0:
        return {frozenset(): Fraction(1)}
    result = defaultdict(Fraction)
    for chosen, chance in _distribution(excluded, draws - 1).items():
        available = {s: w for s, w in SUBSTAT_WEIGHTS.items()
                     if s != excluded and s not in chosen}
        total = sum(available.values())
        for stat, weight in available.items():
            result[chosen | {stat}] += chance * Fraction(weight, total)
    return dict(result)


def substat_chance(main, count=None, required=()):
    """Joint probability of the chosen starting count AND all required stats."""
    required = frozenset(required)
    if not required <= SUBSTAT_WEIGHTS.keys():
        raise ValueError("Unknown substat")
    if count is not None and count not in START_CHANCES:
        raise ValueError("Starting count must be 3, 4 or None")
    if main in required or len(required) > (count or 4):
        return Fraction(0)
    if not required:
        return START_CHANCES.get(count, Fraction(1))
    excluded = main if main in SUBSTAT_WEIGHTS else None
    probability = Fraction(0)
    for n, frequency in START_CHANCES.items():
        if (count is None or n == count) and len(required) <= n:
            probability += frequency * sum(
                p for stats, p in _distribution(excluded, n).items() if required <= stats
            )
    return probability


def per_drop(piece, main, count=None, required=(), set_name="Set 1"):
    """Match probability for one randomly obtained 5-star artifact."""
    if set_name not in SET_CHANCES or main not in MAIN_STATS.get(piece, {}):
        raise ValueError("Unknown set or invalid piece/main stat combination")
    main_chance = Fraction(MAIN_STATS[piece][main], 10000)
    return (SET_CHANCES[set_name] * PIECE_CHANCE * main_chance
            * substat_chance(main, count, required))


def per_run(p):
    """At least one match in a single 20-Resin claim."""
    if not 0 <= p <= 1:
        raise ValueError("Drop chance must be in [0, 1]")
    return p + (1 - p) * SECOND_DROP_CHANCE * p


def chance_after_runs(q, runs):
    """Cumulative success probability for independent runs with match rate q."""
    if not 0 <= q <= 1 or not isinstance(runs, int) or runs < 0:
        raise ValueError("Expected a probability and a non-negative integer run count")
    if not runs or not q:
        return 0.0
    if q == 1:
        return 1.0
    return -math.expm1(runs * math.log1p(-q))


@dataclass(frozen=True)
class FarmPlan:
    run_chance: Fraction
    expected_artifacts: float
    expected_runs: float
    expected_resin: float
    expected_days: float
    planned_resin: int
    planned_days: float
    success_chance: float


def farm_plan(p, runs, daily_resin=DEFAULT_DAILY_RESIN):
    """Separate the fixed budget from the mean cost of farming until a match."""
    if not 0 < daily_resin < math.inf:
        raise ValueError("Daily Resin must be positive and finite")
    q = per_run(p)
    success = chance_after_runs(q, runs)
    expected_runs = float(1 / q) if q else math.inf
    expected_resin = RESIN_PER_RUN * expected_runs
    planned_resin = RESIN_PER_RUN * runs
    return FarmPlan(
        run_chance=q,
        expected_artifacts=float(1 / p) if p else math.inf,
        expected_runs=expected_runs,
        expected_resin=expected_resin,
        expected_days=expected_resin / daily_resin,
        planned_resin=planned_resin,
        planned_days=planned_resin / daily_resin,
        success_chance=success,
    )
