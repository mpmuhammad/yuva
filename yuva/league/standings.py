"""Points table rules. Plain Python with no database access, so it is easy to test."""

from itertools import groupby


def _tally(teams, matches):
	rows = {t: dict(team=t, played=0, won=0, drawn=0, lost=0, gf=0, ga=0, gd=0, points=0) for t in teams}
	for m in matches:
		a, b = rows.get(m["team_a"]), rows.get(m["team_b"])
		if a is None or b is None:
			continue
		for row, scored, conceded in ((a, m["score_a"], m["score_b"]), (b, m["score_b"], m["score_a"])):
			row["played"] += 1
			row["gf"] += scored
			row["ga"] += conceded
			row["won" if scored > conceded else "lost" if scored < conceded else "drawn"] += 1
	return rows


def _score(rows, win, draw):
	for row in rows.values():
		row["gd"] = row["gf"] - row["ga"]
		row["points"] = row["won"] * win + row["drawn"] * draw
	return rows


def compute(teams, matches, win=3, draw=1, tie_breaker="Goal difference", lots=None):
	"""Return the table, best team first.

	`matches` holds finished matches only. `level` is True on a row that the rules cannot
	separate from a neighbour; the committee then draws lots (`lots`: team -> rank).
	"""
	lots = lots or {}
	rows = _score(_tally(teams, matches), win, draw)

	head = dict.fromkeys(teams, (0, 0))
	if tie_breaker == "Match between them":
		by_points = sorted(teams, key=lambda t: rows[t]["points"])
		for _points, tied in groupby(by_points, key=lambda t: rows[t]["points"]):
			tied = list(tied)
			if len(tied) > 1:
				mini = _score(_tally(tied, matches), win, draw)
				head.update({t: (mini[t]["points"], mini[t]["gd"]) for t in tied})

	def merit(team):
		r = rows[team]
		return (-r["points"], -head[team][0], -head[team][1], -r["gd"], -r["gf"])

	order = sorted(teams, key=lambda t: (merit(t), lots.get(t) or 10**6, t))
	out = []
	for i, team in enumerate(order):
		near = [order[j] for j in (i - 1, i + 1) if 0 <= j < len(order)]
		level = any(
			merit(team) == merit(n) and (not lots.get(team) or not lots.get(n) or lots[team] == lots[n])
			for n in near
		)
		out.append({**rows[team], "position": i + 1, "level": level})
	return out
