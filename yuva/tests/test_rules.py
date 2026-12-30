import unittest

from yuva.league import bracket, standings


def match(a, x, y, b):
	return dict(team_a=a, score_a=x, score_b=y, team_b=b)


class TestStandings(unittest.TestCase):
	def test_design_example(self):
		rows = standings.compute(
			["1A", "3B", "5A", "6"], [match("1A", 1, 0, "6"), match("3B", 2, 2, "6"), match("5A", 3, 1, "1A")]
		)
		self.assertEqual(
			[(r["team"], r["points"], r["gd"]) for r in rows],
			[("5A", 3, 2), ("1A", 3, -1), ("3B", 1, 0), ("6", 1, -1)],
		)
		self.assertFalse(any(r["level"] for r in rows))

	def test_match_between_them_beats_goal_difference(self):
		games = [match("A", 1, 0, "B"), match("B", 9, 0, "C"), match("C", 1, 0, "D"), match("A", 0, 1, "D")]
		by_gd = [r["team"] for r in standings.compute("ABCD", games)]
		by_match = [
			r["team"]
			for r in standings.compute(
				"ABC", [*games[:2], match("C", 0, 0, "A")], tie_breaker="Match between them"
			)
		]
		self.assertEqual(by_gd[0], "B")
		self.assertEqual(by_match[0], "A")

	def test_level_teams_need_lots(self):
		games = [match("A", 1, 1, "B")]
		self.assertTrue(all(r["level"] for r in standings.compute("AB", games)))
		rows = standings.compute("AB", games, lots={"B": 1, "A": 2})
		self.assertEqual([r["team"] for r in rows], ["B", "A"])
		self.assertFalse(any(r["level"] for r in rows))


class TestBracket(unittest.TestCase):
	def test_round_robin(self):
		for n in range(2, 12):
			rounds = bracket.round_robin(range(n))
			pairs = [frozenset(p) for r in rounds for p in r]
			self.assertEqual(len(pairs), n * (n - 1) // 2)
			self.assertEqual(len(set(pairs)), len(pairs))
			for r in rounds:
				self.assertEqual(len({t for p in r for t in p}), 2 * len(r))

	def test_two_groups_cross(self):
		games = bracket.build(["A1", "B1", "A2", "B2"])
		self.assertEqual([g["stage"] for g in games], ["Semi-final", "Semi-final", "Final"])
		self.assertEqual([(g["a"][1], g["b"][1]) for g in games[:2]], [("A1", "B2"), ("B1", "A2")])

	def test_every_size_has_one_winner(self):
		for n in range(2, 33):
			games = bracket.build(list(range(1, n + 1)))
			self.assertEqual(len(games), n - 1)
			self.assertEqual(games[-1]["stage"], "Final")
			seeds = [side[1] for g in games for side in (g["a"], g["b"]) if side[0] == "seed"]
			self.assertEqual(sorted(seeds), list(range(1, n + 1)))

	def test_groups_do_not_meet_in_first_round(self):
		for groups in range(2, 9):
			for through in (1, 2):
				tiers = [[f"{g}{p}" for g in "ABCDEFGH"[:groups]] for p in range(1, through + 1)]
				line = bracket.first_round(bracket.separate(tiers, family=lambda s: s[0]))
				for a, b in zip(line[::2], line[1::2], strict=True):
					self.assertFalse(a and b and a[0] == b[0], (groups, through, line))
