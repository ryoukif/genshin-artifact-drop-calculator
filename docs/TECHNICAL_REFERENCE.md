# Artifact probabilities and farming time

This calculator models newly claimed 5★ artifacts at level +0 in an ordinary max-level Domain of Blessing. One run means **one reward claim costing 20 Original Resin**. If you claim several rewards at once, count the corresponding 20-Resin units. Both set choices refer to the domain's two 5★ sets.

## Inputs and evidence

The tables below use community estimates. The calculations are exact under the stated assumptions up to the final conversion to floating point. The game server's implementation and future changes are outside the scope of this model.

- [KQM, Genshin Impact Artifacts Guide](https://keqingmains.com/misc/artifacts/) — see *Artifact Types*, *Main Stats*, *Substats* and *Domains of Blessing*. The guide gives equal set and slot odds, the main stat tables, the 80/20 split at +0, and a mean of 1.065 five-star artifacts per 20 Resin at the highest tier.
- [Celestia, Artifact math](https://celestia.cv/archive/artifact-math) — the *Substat weights* table gives relative weights for the first draw and marginal chances after four draws. [This community derivation on HoYoLAB](https://www.hoyolab.com/article/3547531) explains how the draw order affects the result.
- [HostedGG, World Levels and Adventure Ranks](https://hostedgg.com/blog/genshin-impact-adventure-rank-progression-roadmap-guide) — the AR45 section gives one guaranteed 5★ artifact and a 6.5% chance of a second. The mean alone would be insufficient to specify the distribution.
- [HoYoverse, Effective Resin Management](https://support.hoyoverse.com/hc/en-us/articles/50333934832537-Effective-Resin-Management) — one Resin regenerates every eight minutes up to the storage cap. The default budget of 180 per day assumes uninterrupted regeneration and full allocation to this domain.

## 1. Which artifact dropped?

In `drop_model.py`, `SET_CHANCES` is 1/2 for one specified set and 1 for either set. `PIECE_CHANCE` is 1/5. Each row of `MAIN_STATS` sums to 10,000 basis points. Divide its entries by 10,000 for probabilities conditional on the piece.

- Flower and Plume always have flat HP and flat ATK respectively.
- Sands have HP% at 26.68%, ATK% and DEF% at 26.66% each, Energy Recharge and Elemental Mastery at 10% each.
- Goblets have HP% and ATK% at 19.25% each, DEF% at 19%, Elemental Mastery at 2.5% and each of the seven elemental bonuses and Physical DMG at 5%.
- Circlets have HP%, ATK% and DEF% at 22% each, CRIT Rate, CRIT DMG and Healing Bonus at 10% each, and Elemental Mastery at 4%.

## 2. Which substats are active at +0?

Remove the exact main stat from the ten candidates if present. A flat HP main stat still allows HP%. Each remaining flat HP, ATK and DEF has weight 6. Each CRIT stat has weight 3. HP%, ATK%, DEF%, Energy Recharge and Elemental Mastery each have weight 4.

The function `_distribution` draws without replacement and aggregates paths leading to the same set. Start with probability 1 for the empty set. For each already drawn set S, add the following amount for every remaining stat x.

`P(S plus x) += P(S) × weight(x) / sum(weights still available after S)`

For example, on a Pyro goblet the weight total is 44. The ordered pair CRIT Rate followed by CRIT DMG has probability (3/44) × (3/41) on the first two draws. Both orders and all other valid positions count towards a double-CRIT match.

Let C3 and C4 be the probabilities that all selected stats occur given exactly three or four initial stats. `substat_chance` combines these with `START_CHANCES`.

- **Any** gives 0.8 × C3 + 0.2 × C4.
- **3 Substats** gives 0.8 × C3.
- **4 Substats** gives 0.2 × C4.

An empty selection makes both conditional probabilities 1. Four required stats make C3 zero. A fourth stat activated by upgrading to +4 is outside this calculation, even if it is visible as a preview.

## 3. Artifact chance and run chance

`per_drop` computes p = set chance × piece chance × main stat chance × substat chance.

`per_run` computes q = p + (1 − p) × 0.065 × p. The second artifact contributes to the event “at least one match” only when the first misses. The model assumes independent artifact properties, independent runs and constant reward rates.

## 4. Cost and likelihood

The run that yields the first match counts toward the wait. Under the [geometric distribution](https://stats.libretexts.org/Bookshelves/Probability_Theory/Probability_Mathematical_Statistics_and_Stochastic_Processes_%28Siegrist%29/11%253A_Bernoulli_Trials/11.03%253A_The_Geometric_Distribution), `farm_plan` distinguishes two questions.

**If I stop at my first match, what is my average cost?**

- Mean number of artifacts inspected in sequence until the first match = 1/p.
- Mean number of 20-Resin claims until the first successful claim = 1/q.
- Mean Resin = 20/q. Mean days = 20/(q × daily budget).
- If the target is impossible, the mean wait is infinite. The UI shows a dash.

**If I complete N runs, what are my chances?**

- Cost = 20 × N. Time = cost / daily budget, in fractional days of Resin.
- Probability of at least one match = 1 − (1 − q)^N. Zero runs give zero chance.
- A very high probability may round to 100%. The display uses a lower bound in that case.

The daily budget estimates regeneration time, excluding existing inventory and play-session schedules. Changing it only affects days. The calculations exclude upgrades, strongboxes, crafting, special reward events and any extra drops from other game modes.

## Worked checks

**One set, Elemental Mastery goblet, Any, no required substats**

p = 0.5 × 0.2 × 0.025 = 0.0025. The per-run chance q is 0.00266209375. The average is 400 artifacts or 375.64 runs, about 7,512.88 Resin or 41.74 days at 180 Resin/day. A fixed 100-run plan costs 2,000 Resin and has a 23.399328% chance of at least one match.

**One set, Pyro goblet, four starting stats including both CRIT stats**

C4 is about 0.06693227026. The chance per artifact is 0.5 × 0.2 × 0.05 × 0.2 × C4, about 0.006693%. The mean is about 14,028.67 runs. In 100 runs the chance is about 0.710316%.

## Implementation and verification

Weights and the two single-trial probabilities use [Python fractions.Fraction](https://docs.python.org/3/library/fractions.html). To retain precision for rare events, `chance_after_runs` evaluates `-expm1(N × log1p(-q))` using [Python math](https://docs.python.org/3/library/math.html#math.expm1). It handles the endpoints explicitly. Intermediate values are never rounded for display before reuse.

From the project directory, run `python -m unittest discover -s tests -v`. The tests use an independent ordered-draw enumeration, exact rational comparisons, worked examples and an offscreen Qt session. They check the model against the cited inputs and cannot validate the game's server-side rates.
