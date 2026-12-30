import frappe

from yuva.api.public import events, match_list
from yuva.league import access, scoring


@frappe.whitelist(methods=["GET"])
def matches():
	"""The matches this person may update."""
	season = access.active_season()
	if not access.is_committee() and not access.scorer_rule(season.name):
		frappe.throw(frappe._("You are not a scorer this season."), frappe.PermissionError)
	return [m for m in match_list(season.name) if access.can_score(frappe._dict(m, season=season.name))]


@frappe.whitelist(methods=["GET"])
def match(name: str):
	doc = frappe.get_doc("Yuva Match", name)
	access.require_scorer(doc)
	return board(doc.name)


def board(name):
	doc = frappe.get_doc("Yuva Match", name)
	season = frappe.get_cached_doc("Yuva Season", doc.season)
	m = match_list(doc.season, {"name": name})[0]
	players = frappe.get_all(
		"Yuva Player",
		filters={"team": ["in", [doc.team_a or "", doc.team_b or ""]]},
		fields=["name", "team", "jersey_no", "full_name"],
		order_by="jersey_no",
	)
	m.players = {
		"a": [p for p in players if p.team == doc.team_a],
		"b": [p for p in players if p.team == doc.team_b],
	}
	m.events = events(name, {p.name: p.full_name for p in players}, m)
	m.knockout = doc.stage not in ("Group", "League")
	m.extra_time = m.knockout and season.knockout_level.startswith("Extra time")
	m.can_correct = access.is_committee()
	return m


@frappe.whitelist(methods=["POST"])
def set_state(name: str, state: str, penalties_a: int | None = None, penalties_b: int | None = None):
	scoring.set_state(scoring.lock(name), state, penalties_a, penalties_b)
	return board(name)


@frappe.whitelist(methods=["POST"])
def move_clock(name: str, by: int):
	scoring.move_clock(scoring.lock(name), 1 if by > 0 else -1)
	return board(name)


@frappe.whitelist(methods=["POST"])
def add_event(name: str, side: str, event_type: str, player: str | None = None, minute: int | None = None):
	doc = scoring.lock(name)
	scoring.add_event(doc, doc.team_a if side == "a" else doc.team_b, event_type, player, minute)
	return board(name)


@frappe.whitelist(methods=["POST"])
def undo(name: str, event: str | None = None):
	scoring.remove_event(scoring.lock(name), event)
	return board(name)
