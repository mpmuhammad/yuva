"""Fixture building: round robin for groups and a single-elimination bracket with byes."""

import random

STAGES = ["Final", "Semi-final", "Quarter-final", "Round of 16", "Round of 32"]
MAX_KNOCKOUT_TEAMS = 2 ** len(STAGES)


def round_robin(teams):
	"""Rounds of (a, b) pairs. Each team plays every other team once and at most once a round."""
	ring = list(teams)
	if len(ring) % 2:
		ring.append(None)
	half = len(ring) // 2
	rounds = []
	for n in range(len(ring) - 1):
		pairs = [(ring[i], ring[-1 - i]) for i in range(half)]
		pairs = [p for p in pairs if None not in p]
		rounds.append([(b, a) if n % 2 else (a, b) for a, b in pairs])
		ring = [ring[0], ring[-1], *ring[1:-1]]
	return rounds


def seed_positions(size):
	order = [1]
	while len(order) < size:
		total = len(order) * 2 + 1
		order = [x for seed in order for x in (seed, total - seed)]
	return order


def _size(count):
	size = 2
	while size < count:
		size *= 2
	return size


def first_round(seeds):
	"""Seeds in bracket order, with None where a team has a bye."""
	size = _size(len(seeds))
	return [seeds[p - 1] if p <= len(seeds) else None for p in seed_positions(size)]


def _conflicts(seeds, family):
	line = first_round(seeds)
	pairs = zip(line[::2], line[1::2], strict=True)
	near = sum(1 for a, b in pairs if a and b and family(a) == family(b))
	half = len(line) // 2
	same_half = 0
	for part in (line[:half], line[half:]):
		names = [family(x) for x in part if x]
		same_half += len(names) - len(set(names))
	return near * 100 + same_half


def separate(tiers, family, rng=None, tries=300):
	"""Order the seeds so that members of one family (a branch, a group) meet as late as possible.

	Seeds only move inside their own tier: group winners stay ahead of runners-up.
	"""
	rng = rng or random.Random(0)
	best = [x for tier in tiers for x in tier]
	best_cost = _conflicts(best, family)
	for _ in range(tries):
		if not best_cost:
			break
		trial = [x for tier in tiers for x in rng.sample(tier, len(tier))]
		cost = _conflicts(trial, family)
		if cost < best_cost:
			best, best_cost = trial, cost
	return best


def build(seeds):
	"""Return the knockout matches, first round first.

	Each match is {key, stage, a, b}; a side is ("seed", x) or ("winner", key).
	"""
	if not 2 <= len(seeds) <= MAX_KNOCKOUT_TEAMS:
		raise ValueError("A knockout needs between 2 and %s teams" % MAX_KNOCKOUT_TEAMS)
	levels = {}

	def walk(line, depth):
		if len(line) == 1:
			return ("seed", line[0]) if line[0] is not None else None
		half = len(line) // 2
		a, b = walk(line[:half], depth + 1), walk(line[half:], depth + 1)
		if a is None or b is None:
			return a or b
		games = levels.setdefault(depth, [])
		key = (depth, len(games))
		games.append(dict(key=key, stage=STAGES[depth], a=a, b=b))
		return ("winner", key)

	walk(first_round(seeds), 0)
	return [m for depth in sorted(levels, reverse=True) for m in levels[depth]]
