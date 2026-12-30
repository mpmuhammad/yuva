"""Everything that happens during a match: clock, goals, cards and the final whistle."""

import frappe
from frappe import _
from frappe.utils import now_datetime, time_diff_in_seconds

from yuva.league import access, fixtures, public_cache

RUNNING = ("1st half", "2nd half", "Extra time")
STATES = ("Not started", "1st half", "Half time", "2nd half", "Extra time", "Penalties", "Full time")
GOALS = ("Goal", "Own Goal")


def lock(name):
	"""Load the match and hold its row, so two scorers cannot overwrite each other."""
	match = frappe.get_doc("Yuva Match", name, for_update=True)
	access.require_scorer(match)
	if match.state == "Full time" and not access.is_committee():
		frappe.throw(_("The match is over. Only the committee can correct it."), frappe.PermissionError)
	return match


def minute(match):
	base = match.clock_base or 0
	if match.state in RUNNING and match.clock_started:
		base += int(time_diff_in_seconds(now_datetime(), match.clock_started) // 60)
	return max(0, base)


def recount(name):
	match = frappe.get_doc("Yuva Match", name)
	goals = frappe.get_all(
		"Yuva Match Event", filters={"match": name, "event_type": ["in", GOALS]}, pluck="team"
	)
	match.db_set({"score_a": goals.count(match.team_a), "score_b": goals.count(match.team_b)})
	if match.state == "Full time":
		match.db_set("winner", winner(match))
		fixtures.resolve(frappe.get_doc("Yuva Season", match.season))
	public_cache.clear()


def winner(match):
	if match.score_a != match.score_b:
		return match.team_a if match.score_a > match.score_b else match.team_b
	if match.stage in fixtures.GROUP_STAGES:
		return None
	if match.penalties_a == match.penalties_b:
		frappe.throw(_("A knockout match needs a winner. Enter the penalty score."))
	return match.team_a if match.penalties_a > match.penalties_b else match.team_b


def set_state(match, state, penalties_a=None, penalties_b=None):
	if state not in STATES:
		frappe.throw(_("Unknown match state."))
	if not match.team_a or not match.team_b:
		frappe.throw(_("Both teams must be known before the match starts."))
	season = frappe.get_cached_doc("Yuva Season", match.season)
	knockout = match.stage not in fixtures.GROUP_STAGES
	if state == "Penalties" and not knockout:
		frappe.throw(_("Only knockout matches have penalties."))
	if state == "Extra time" and not (knockout and season.knockout_level.startswith("Extra time")):
		frappe.throw(_("This season does not use extra time here."))
	if state == "Not started" and frappe.db.exists("Yuva Match Event", {"match": match.name}):
		frappe.throw(_("Remove the goals and cards first."))
	if match.state == "Not started" and state == "Full time":
		frappe.throw(_("Start the match first."))

	was = match.state
	half = season.half_minutes or 0
	values = {"state": state, "clock_base": minute(match), "clock_started": None}
	if state in RUNNING:
		values["clock_started"] = now_datetime()
		if was in ("Not started", "Half time", "Penalties") or state == "1st half":
			values["clock_base"] = {"1st half": 0, "2nd half": half, "Extra time": 2 * half}[state]
		if was == "Full time":
			values["clock_base"] = match.clock_base or 0
	elif state == "Not started":
		values["clock_base"] = 0
	values["winner"] = None
	if state == "Full time":
		level = knockout and match.score_a == match.score_b
		values["penalties_a"] = penalties_a or 0 if level else 0
		values["penalties_b"] = penalties_b or 0 if level else 0
		match.update(values)
		if level and (penalties_a is None or penalties_b is None):
			frappe.throw(_("A knockout match needs a winner. Enter the penalty score."))
		values["winner"] = winner(match)
	match.db_set(values)
	if "Full time" in (was, state):
		fixtures.resolve(season)
	public_cache.clear()


def move_clock(match, by):
	if match.state not in RUNNING:
		frappe.throw(_("The clock runs only during play."))
	if minute(match) + by >= 0:
		match.db_set("clock_base", (match.clock_base or 0) + by)
	public_cache.clear()


def add_event(match, team, event_type, player=None, at=None):
	if match.state in ("Not started", "Penalties"):
		frappe.throw(_("Goals and cards can be added only during the match."))
	return frappe.get_doc(
		doctype="Yuva Match Event",
		match=match.name,
		team=team,
		player=player,
		event_type=event_type,
		minute=minute(match) if at is None else at,
	).insert(ignore_permissions=True)


def remove_event(match, event=None):
	filters = {"match": match.name}
	if event:
		filters["name"] = event
	name = frappe.get_all("Yuva Match Event", filters, order_by="creation desc", limit=1, pluck="name")
	if not name:
		frappe.throw(_("There is nothing to undo."))
	frappe.delete_doc("Yuva Match Event", name[0], ignore_permissions=True, force=True)
