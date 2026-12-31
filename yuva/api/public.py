"""What everyone can see without signing in. Never return phone numbers, IDs, dates of birth or files here."""

import frappe
from frappe import _

from yuva.league import access, fixtures, public_cache, scoring

SEASON_FIELDS = (
	"name", "competition_name", "season_number", "logo", "main_color", "second_color", "match_date", "last_match_date", "run_by",
	"kickoff_time", "ground", "registration_opens", "registration_closes", "committee_contact", "format",
	"half_minutes", "teams_through", "max_teams_per_unit", "players_per_team", "fee_per_team",
	"draw_confirmed", "show_live", "show_teams", "show_timeline", "show_lineups", "show_table",
)  # fmt: skip


@frappe.whitelist(allow_guest=True, methods=["GET"])
def season():
	doc = access.active_season(throw=False)
	if not doc:
		return None
	out = {f: doc.get(f) for f in SEASON_FIELDS}
	out["kickoff_time"] = str(doc.kickoff_time)[:-3] if doc.kickoff_time else None
	out["registration"] = doc.registration_state()
	return out


def team_names(season):
	rows = frappe.get_all("Yuva Team", {"season": season}, ["name", "team_name"])
	return {r.name: r.team_name for r in rows}


def team_logos(season):
	rows = frappe.get_all("Yuva Team", {"season": season, "club_logo": ["is", "set"]}, ["name", "club_logo"])
	return {r.name: r.club_logo for r in rows}


def match_list(season, filters=None):
	names = team_names(season)
	logos = team_logos(season)
	rows = frappe.get_all(
		"Yuva Match",
		filters={"season": season, **(filters or {})},
		fields=[
			"name", "season", "match_no", "stage", "group_name", "team_a", "team_b", "slot_a", "slot_b", "kickoff", "ground",
			"referee", "state", "score_a", "score_b", "penalties_a", "penalties_b", "winner", "clock_base",
			"clock_started",
		],
		order_by="match_no",
	)  # fmt: skip
	numbers = dict(frappe.get_all("Yuva Match", {"season": season}, ["name", "match_no"], as_list=True))
	for m in rows:
		m.minute = scoring.minute(m)
		m.name_a = names.get(m.team_a) or fixtures.slot_label(m.slot_a, numbers)
		m.name_b = names.get(m.team_b) or fixtures.slot_label(m.slot_b, numbers)
		m.logo_a, m.logo_b = logos.get(m.team_a), logos.get(m.team_b)
		for private in ("clock_base", "clock_started", "slot_a", "slot_b", "season"):
			m.pop(private, None)
	return rows


def need(doc, flag):
	if not doc.get(flag):
		frappe.throw(_("This is not public yet."), frappe.PermissionError)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def live():
	doc = access.active_season()
	need(doc, "show_live")

	def make():
		last = frappe.get_all(
			"Yuva Match Event",
			filters={"event_type": ["in", scoring.GOALS], "match": ["like", f"{doc.name}-M%"]},
			fields=["match", "player", "minute", "event_type"],
			order_by="creation",
		)
		last = {e.match: e for e in last}
		matches = match_list(doc.name)
		for m in matches:
			goal = last.get(m.name)
			if goal and m.state not in ("Not started", "Full time"):
				who = (
					frappe.db.get_value("Yuva Player", goal.player, "full_name")
					if goal.player
					else _("Own goal")
				)
				m.last_goal = {"name": who, "minute": goal.minute}
		return matches

	return public_cache.get(f"live:{doc.name}", make)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def teams():
	"""The teams of approved units. The players come only after the committee has confirmed the team."""
	doc = access.active_season()
	need(doc, "show_teams")

	def make():
		approved = frappe.get_all(
			"Yuva Unit Registration", {"season": doc.name, "status": "Approved"}, pluck="name"
		)
		rows = frappe.get_all(
			"Yuva Team",
			filters={"registration": ["in", approved or [""]]},
			fields=["name", "team_name", "unit", "group_name", "club_logo", "status"],
			order_by="team_name",
		)
		confirmed = [t.name for t in rows if t.status == "Confirmed"]
		players = frappe.get_all(
			"Yuva Player",
			filters={"team": ["in", (confirmed if doc.show_lineups else []) or [""]]},
			fields=["team", "jersey_no", "full_name", "position", "is_captain"],
			order_by="jersey_no",
		)
		return [
			{
				"name": t.name,
				"team_name": t.team_name,
				"unit": t.unit,
				"group": t.group_name,
				"logo": t.club_logo,
				"confirmed": t.status == "Confirmed",
				"players": [player_out(p) for p in players if p.team == t.name],
			}
			for t in rows
		]

	return public_cache.get(f"teams:{doc.name}", make)


def player_out(p):
	return {"no": p.jersey_no, "name": p.full_name, "position": p.position, "captain": bool(p.is_captain)}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def match(name: str):
	doc = access.active_season()
	need(doc, "show_live")

	def make():
		rows = match_list(doc.name, {"name": name})
		if not rows:
			return {}
		m = rows[0]
		teams = [t for t in (m.team_a, m.team_b) if t]
		players = frappe.get_all(
			"Yuva Player",
			filters={"team": ["in", teams or [""]]},
			fields=["name", "team", "jersey_no", "full_name", "position", "is_captain"],
			order_by="jersey_no",
		)
		full_name = {p.name: p.full_name for p in players}
		if doc.show_timeline:
			m.events = events(name, full_name, m)
		if doc.show_lineups:
			m.lineups = {
				side: [player_out(p) for p in players if p.team == m[f"team_{side}"]] for side in ("a", "b")
			}
		m.half_minutes = doc.half_minutes
		m.break_minutes = doc.break_minutes
		return m

	out = public_cache.get(f"match:{name}", make)
	if not out:
		frappe.throw(_("Match not found."), frappe.DoesNotExistError)
	return out


def events(name, full_name, m):
	"""Goals and cards in order, each goal with the score after it."""
	score = {"a": 0, "b": 0}
	out = []
	for e in frappe.get_all(
		"Yuva Match Event",
		filters={"match": name},
		fields=["name", "team", "player", "event_type", "minute", "creation"],
		order_by="minute, creation",
	):
		side = "a" if e.team == m.team_a else "b"
		if e.event_type in scoring.GOALS:
			score[side] += 1
		out.append(
			{
				"name": e.name,
				"side": side,
				"type": e.event_type,
				"minute": e.minute,
				"player": full_name.get(e.player),
				"score": [score["a"], score["b"]] if e.event_type in scoring.GOALS else None,
			}
		)
	return out


@frappe.whitelist(allow_guest=True, methods=["GET"])
def table():
	doc = access.active_season()
	need(doc, "show_table")

	def make():
		matches = match_list(doc.name)
		groups = []
		if doc.format != fixtures.KNOCKOUT and doc.draw_confirmed:
			names = team_names(doc.name)
			logos = team_logos(doc.name)
			for g in fixtures.group_names(doc):
				rows = [
					{
						**r,
						"team_name": names[r["team"]],
						"logo": logos.get(r["team"]),
						"through": r["position"] <= doc.teams_through,
					}
					for r in fixtures.table(doc, g)
				]
				groups.append(
					{
						"name": g,
						"label": _("Group {0}").format(g) if doc.format == fixtures.GROUPS else _("League"),
						"rows": rows,
						"matches": [
							m for m in matches if m.group_name == g and m.stage in fixtures.GROUP_STAGES
						],
					}
				)
		return {"groups": groups, "knockout": [m for m in matches if m.stage not in fixtures.GROUP_STAGES]}

	return public_cache.get(f"table:{doc.name}", make)
