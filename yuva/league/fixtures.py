"""Draw, matches, points tables and who goes through. All database work for the competition."""

import random

import frappe
from frappe import _

from yuva.league import bracket, standings

GROUPS = "Groups then Knockout"
LEAGUE = "League"
KNOCKOUT = "Knockout"
GROUP_STAGES = ("Group", "League")
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def confirmed_teams(season):
	return frappe.get_all(
		"Yuva Team",
		filters={"season": season, "status": "Confirmed"},
		fields=["name", "branch", "team_letter", "team_name", "group_name", "lots_rank"],
		order_by="branch, team_letter",
	)


def group_names(season):
	if season.format == LEAGUE:
		return ["League"]
	return list(LETTERS[: season.number_of_groups])


def random_groups(season, rng=None):
	"""Spread the teams evenly. Teams of one branch land in different groups when there is room."""
	rng = rng or random.SystemRandom()
	by_branch = {}
	for t in confirmed_teams(season.name):
		by_branch.setdefault(t.branch, []).append(t.name)
	branches = list(by_branch)
	rng.shuffle(branches)
	names = group_names(season)
	line = [t for b in branches for t in by_branch[b]]
	return {t: names[i % len(names)] for i, t in enumerate(line)}


def save_groups(season, chosen):
	if season.draw_confirmed:
		frappe.throw(_("The groups are confirmed. Reopen them first."))
	names = set(group_names(season))
	teams = {t.name for t in confirmed_teams(season.name)}
	for team, group in chosen.items():
		if team not in teams:
			frappe.throw(_("{0} is not a confirmed team of this season.").format(team))
		if group not in names:
			frappe.throw(_("There is no group {0}.").format(group))
		frappe.db.set_value("Yuva Team", team, "group_name", group)


def _check_groups(season, teams):
	names = group_names(season)
	groups = {g: [t for t in teams if t.group_name == g] for g in names}
	if any(t.group_name not in groups for t in teams):
		frappe.throw(_("Put every team in a group first."))
	per_branch = {}
	for t in teams:
		per_branch[t.branch] = per_branch.get(t.branch, 0) + 1
	for g, members in groups.items():
		if len(members) < 2:
			frappe.throw(_("Group {0} needs at least 2 teams.").format(g))
		if season.format == GROUPS and len(members) < season.teams_through:
			frappe.throw(_("Group {0} has fewer teams than the number that goes through.").format(g))
		for branch in {t.branch for t in members}:
			together = sum(1 for t in members if t.branch == branch)
			if together > 1 and per_branch[branch] <= len(names):
				frappe.throw(_("{0} has {1} teams in group {2}. Move one.").format(branch, together, g))
	return groups


def confirm_draw(season):
	"""Create every match of the season from the groups, or from a random knockout draw."""
	if season.draw_confirmed:
		frappe.throw(_("The draw is already confirmed."))
	teams = confirmed_teams(season.name)
	if len(teams) < 2:
		frappe.throw(_("At least 2 confirmed teams are needed."))
	if season.format == LEAGUE:
		for t in teams:
			t.group_name = "League"
			frappe.db.set_value("Yuva Team", t.name, "group_name", "League")

	number = 0
	if season.format != KNOCKOUT:
		groups = _check_groups(season, teams)
		schedules = [(g, bracket.round_robin([t.name for t in members])) for g, members in groups.items()]
		for n in range(max(len(rounds) for _g, rounds in schedules)):
			for g, rounds in schedules:
				for a, b in rounds[n] if n < len(rounds) else []:
					number += 1
					stage = "League" if season.format == LEAGUE else "Group"
					_new_match(season, number, stage, team_a=a, team_b=b, group_name=g)

	if season.format == GROUPS:
		tiers = [[f"G|{g}|{place}" for g in groups] for place in range(1, season.teams_through + 1)]
		seeds = bracket.separate(tiers, family=lambda s: s.split("|")[1])
		_new_knockout(season, seeds, number)
	elif season.format == KNOCKOUT:
		branch = {t.name: t.branch for t in teams}
		names = [t.name for t in teams]
		random.SystemRandom().shuffle(names)
		seeds = bracket.separate([names], family=branch.get, rng=random.SystemRandom())
		_new_knockout(season, [f"T|{t}" for t in seeds], number)

	season.db_set("draw_confirmed", 1)
	resolve(season)


def _new_match(season, number, stage, **values):
	return frappe.get_doc(
		doctype="Yuva Match",
		season=season.name,
		match_no=number,
		stage=stage,
		ground=season.ground,
		**values,
	).insert(ignore_permissions=True)


def _new_knockout(season, seeds, number):
	if not 2 <= len(seeds) <= bracket.MAX_KNOCKOUT_TEAMS:
		frappe.throw(_("A knockout needs between 2 and {0} teams.").format(bracket.MAX_KNOCKOUT_TEAMS))
	made = {}
	for m in bracket.build(seeds):
		number += 1
		slots = [x if kind == "seed" else f"W|{made[x]}" for kind, x in (m["a"], m["b"])]
		made[m["key"]] = _new_match(season, number, m["stage"], slot_a=slots[0], slot_b=slots[1]).name


def reset_draw(season):
	if frappe.db.exists("Yuva Match", {"season": season.name, "state": ["!=", "Not started"]}):
		frappe.throw(_("A match has already started, so the groups cannot change."))
	for name in frappe.get_all("Yuva Match", filters={"season": season.name}, pluck="name"):
		frappe.delete_doc("Yuva Match", name, ignore_permissions=True, force=True)
	season.db_set("draw_confirmed", 0)


def table(season, group):
	teams = frappe.get_all(
		"Yuva Team",
		filters={"season": season.name, "group_name": group, "status": "Confirmed"},
		fields=["name", "lots_rank"],
	)
	matches = frappe.get_all(
		"Yuva Match",
		filters={
			"season": season.name,
			"group_name": group,
			"stage": ["in", GROUP_STAGES],
			"state": "Full time",
		},
		fields=["team_a", "team_b", "score_a", "score_b"],
	)
	return standings.compute(
		[t.name for t in teams],
		matches,
		win=season.win_points,
		draw=season.draw_points,
		tie_breaker=season.tie_breaker,
		lots={t.name: t.lots_rank for t in teams if t.lots_rank},
	)


def group_finished(season, group):
	filters = {"season": season.name, "group_name": group, "stage": ["in", GROUP_STAGES]}
	return not frappe.db.exists("Yuva Match", {**filters, "state": ["!=", "Full time"]})


def undecided(season):
	"""Finished groups where the last place that goes through is level and lots must be drawn."""
	if season.format != GROUPS or not season.draw_confirmed:
		return []
	out = []
	for g in group_names(season):
		if group_finished(season, g):
			rows = table(season, g)
			# Places matter as well: first and second meet different opponents.
			if any(r["level"] for r in rows[: season.teams_through]):
				out.append(g)
	return out


def resolve(season):
	"""Fill knockout matches whose teams are now known.

	Raises if a corrected result would change a knockout match that has already started.
	"""
	if season.format == LEAGUE:
		return
	places = {}
	if season.format == GROUPS:
		waiting = undecided(season)
		for g in group_names(season):
			if g not in waiting and group_finished(season, g):
				for row in table(season, g):
					places[f"G|{g}|{row['position']}"] = row["team"]

	winners = {}
	matches = frappe.get_all(
		"Yuva Match",
		filters={"season": season.name, "stage": ["not in", GROUP_STAGES]},
		fields=["name", "match_no", "slot_a", "slot_b", "team_a", "team_b", "state", "winner"],
		order_by="match_no",
	)

	def who(slot):
		kind, _sep, rest = slot.partition("|")
		if kind == "T":
			return rest
		return winners.get(rest) if kind == "W" else places.get(slot)

	for m in matches:
		a, b = who(m.slot_a), who(m.slot_b)
		if (a, b) != (m.team_a, m.team_b):
			if m.state != "Not started":
				frappe.throw(
					_(
						"Match {0} has already started with these teams, so this change is not possible."
					).format(m.match_no)
				)
			frappe.db.set_value("Yuva Match", m.name, {"team_a": a, "team_b": b, "winner": None})
		winners[m.name] = m.winner if m.state == "Full time" else None


def slot_label(slot, numbers=None):
	kind, _sep, rest = (slot or "").partition("|")
	if kind == "G":
		group, place = rest.split("|")
		words = {"1": _("First"), "2": _("Second"), "3": _("Third"), "4": _("Fourth")}
		return _("{0} in Group {1}").format(words.get(place, place), group)
	if kind == "W":
		number = (numbers or {}).get(rest) or frappe.db.get_value("Yuva Match", rest, "match_no")
		return _("Winner of match {0}").format(number)
	return _("To be decided")
