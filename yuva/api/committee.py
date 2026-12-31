import frappe
from frappe import _

from yuva.api.public import match_list, team_names
from yuva.league import access, checks, files, fixtures, mail
from yuva.yuva.doctype.yuva_player.yuva_player import plain

SETTINGS = (
	"competition_name", "season_number", "main_color", "second_color", "match_date", "last_match_date", "kickoff_time", "ground", "run_by",
	"registration_opens", "registration_closes", "committee_contact", "format", "number_of_groups", "teams_through",
	"win_points", "draw_points", "tie_breaker", "half_minutes", "break_minutes", "knockout_level",
	"max_teams_per_unit", "players_per_team", "fee_per_team", "upi_id", "show_live", "show_teams", "show_timeline",
	"show_lineups", "show_table",
)  # fmt: skip


@frappe.whitelist(methods=["GET"])
def registrations():
	access.require_committee()
	season = access.active_season()
	rows = frappe.get_all(
		"Yuva Unit Registration",
		filters={"season": season.name},
		fields=[
			"name", "unit", "status", "team_count", "team_code",
			"upi_transaction_no", "payment_proof", "affidavit", "fee_status", "affidavit_status", "correction_note",
			"payment_mode", "cash_given_to", "contact_role", "contact_name", "contact_mobile", "contact_email", "link_token",
		],
		order_by="unit",
	)  # fmt: skip
	contacts = {
		u.name: u
		for u in frappe.get_all("Yuva Unit", fields=["name", "secretary_name", "mobile", "email", "user"])
	}
	clubs = frappe.get_all(
		"Yuva Registration Team",
		filters={"parenttype": "Yuva Unit Registration", "parent": ["in", [r.name for r in rows] or [""]]},
		fields=["parent", "club_name", "manager_name", "manager_email", "manager_mobile"],
		order_by="idx",
	)
	counts = dict(
		frappe.get_all(
			"Yuva Player",
			{"season": season.name},
			["team", {"COUNT": "name", "as": "n"}],
			group_by="team",
			as_list=True,
		)
	)
	teams = frappe.get_all("Yuva Team", {"season": season.name}, ["name", "registration"])
	for r in rows:
		unit = contacts[r.unit]
		r.email = unit.email if unit.user else None
		r.clubs = [c for c in clubs if c.parent == r.name]
		r.players = sum(counts.get(t.name, 0) for t in teams if t.registration == r.name)
		r.players_needed = r.team_count * season.players_per_team
		r.fee_total = (season.fee_per_team or 0) * r.team_count
	return rows


@frappe.whitelist(methods=["POST"])
def verify(name: str, fee_status: str, affidavit_status: str, note: str | None = None):
	access.require_committee()
	doc = frappe.get_doc("Yuva Unit Registration", name)
	if fee_status == "Accepted" and not doc.is_paid():
		frappe.throw(_("The unit has not sent the payment yet."))
	if affidavit_status == "Accepted" and not doc.affidavit:
		frappe.throw(_("The unit has not sent the affidavit yet."))
	doc.update({"fee_status": fee_status, "affidavit_status": affidavit_status, "correction_note": note})
	doc.save()
	return registrations()


@frappe.whitelist(methods=["POST"])
def remove_interest(name: str):
	"""The form is open to everyone, so a wrong or false one can be removed. The unit can then send again."""
	access.require_committee()
	if frappe.db.get_value("Yuva Unit Registration", name, "status") == "Approved":
		frappe.throw(_("This unit is already approved."))
	frappe.delete_doc("Yuva Unit Registration", name, ignore_permissions=True)
	return registrations()


@frappe.whitelist(methods=["GET"])
def teams():
	access.require_committee()
	season = access.active_season()
	rows = frappe.get_all(
		"Yuva Team",
		filters={"season": season.name},
		fields=[
			"name",
			"team_name",
			"club_logo",
			"unit",
			"team_letter",
			"status",
			"correction_note",
			"group_name",
			"link_token",
			"manager_name",
			"manager_email",
			"manager_mobile",
		],
		order_by="unit, team_letter",
	)
	players = frappe.get_all(
		"Yuva Player",
		filters={"season": season.name},
		fields=["name", "team", "jersey_no", "full_name", "position", "jersey_size", "is_captain", "consent", "mobile", "photo"],
		order_by="jersey_no",
	)  # fmt: skip
	names = {t.name: t.team_name for t in rows}
	same = {}
	for p in players:
		same.setdefault(plain(p.full_name), []).append(p)
	for p in players:
		# One person may play for one team only. The original ID shows whether these are two people.
		p.same_name = sorted(
			{names[o.team] for o in same[plain(p.full_name)] if o.team not in (p.team, None)}
		)
	for t in rows:
		t.players = [p for p in players if p.team == t.name]
	return {
		"teams": rows,
		"old_ids": len(old_ids(season.name)),
		"players_per_team": season.players_per_team,
		"draw_confirmed": season.draw_confirmed,
	}


@frappe.whitelist(methods=["POST"])
def review_team(name: str, status: str, note: str | None = None):
	access.require_committee()
	if status not in ("Confirmed", "Correction"):
		frappe.throw(_("Choose confirm or correct."))
	if status == "Correction" and not (note or "").strip():
		frappe.throw(_("Write what the unit must correct."))
	doc = frappe.get_doc("Yuva Team", name)
	if doc.status not in ("Submitted", "Confirmed"):
		frappe.throw(_("The unit has not submitted this team yet."))
	doc.update({"status": status, "correction_note": note if status == "Correction" else None})
	doc.save()
	return teams()


@frappe.whitelist(methods=["GET"])
def settings():
	access.require_committee()
	season = access.active_season(throw=False)
	return {
		"season": season.as_dict() if season else None,
		"seasons": frappe.get_all(
			"Yuva Season", fields=["name", "season_number", "is_active"], order_by="season_number desc"
		),
		"grounds": frappe.get_all("Yuva Ground", pluck="name"),
	}


@frappe.whitelist(methods=["POST"])
def save_settings(values: dict):
	access.require_committee()
	doc = frappe.get_doc("Yuva Season", access.active_season().name)
	if values.get("ground"):
		add_named("Yuva Ground", "ground_name", values["ground"])
	values.pop("season_number", None)
	doc.update({k: (None if v == "" else v) for k, v in values.items() if k in SETTINGS})
	doc.save()
	return settings()


@frappe.whitelist(methods=["POST"])
def new_season(season_number: int):
	"""Start a new active season with the settings of the current one."""
	access.require_committee()
	old = access.active_season(throw=False)
	doc = frappe.new_doc("Yuva Season")
	if old:
		dated = (
			"season_number",
			"match_date",
			"last_match_date",
			"registration_opens",
			"registration_closes",
		)
		doc.update({k: old.get(k) for k in (*SETTINGS, "logo", "affidavit_format") if k not in dated})
	doc.update({"season_number": season_number, "is_active": 1})
	doc.insert()
	return settings()


@frappe.whitelist(methods=["POST"])
def upload_setting(field: str):
	access.require_committee()
	if field not in ("logo", "affidavit_format"):
		frappe.throw(_("Unknown file."))
	doc = frappe.get_doc("Yuva Season", access.active_season().name)
	shared = frappe.db.exists("Yuva Season", {field: doc.get(field), "name": ["!=", doc.name]})
	if shared:
		doc.set(field, None)
	files.store(doc, field, private=False)
	doc.save()
	return settings()


def add_named(doctype, field, value):
	value = " ".join(value.split())
	if value and not frappe.db.exists(doctype, value):
		frappe.get_doc({"doctype": doctype, field: value}).insert()


@frappe.whitelist(methods=["GET"])
def units():
	access.require_committee()
	season = access.active_season(throw=False)
	rows = frappe.get_all(
		"Yuva Unit",
		fields=["name", "unit_name", "enabled", "secretary_name", "email", "mobile", "user"],
		order_by="unit_name",
	)
	status = {}
	if season:
		status = dict(
			frappe.get_all(
				"Yuva Unit Registration", {"season": season.name}, ["unit", "status"], as_list=True
			)
		)
	for r in rows:
		r.registration = status.get(r.name)
	return rows


@frappe.whitelist(methods=["POST"])
def save_unit(
	unit_name: str,
	secretary_name: str | None = None,
	email: str | None = None,
	mobile: str | None = None,
	name: str | None = None,
	enabled: int = 1,
):
	"""Add a unit, or change one. A unit gets its login when its interest is approved."""
	access.require_committee()
	doc = (
		frappe.get_doc("Yuva Unit", name)
		if name
		else frappe.new_doc("Yuva Unit", unit_name=checks.words(unit_name))
	)
	old_email = doc.email
	doc.update({"secretary_name": secretary_name, "email": email, "mobile": mobile, "enabled": enabled})
	doc.save()
	if doc.enabled and doc.user and doc.email != old_email:
		invite(doc)
	return units()


@frappe.whitelist(methods=["POST"])
def invite_unit(name: str):
	access.require_committee()
	doc = frappe.get_doc("Yuva Unit", name)
	if not doc.user or not doc.enabled:
		frappe.throw(_("This unit gets its login when its interest is approved."))
	invite(doc)
	return {"ok": True}


def invite(unit):
	"""Email the login. A unit that never signed in gets a new password, one that did keeps its own."""
	secret, sign_in = mail.login_lines(unit, again=True)
	mail.to_unit(
		unit.name,
		_("Sign in for {0}").format(unit.unit_name),
		[
			_("This is the login of {0} for the football league.").format(unit.unit_name),
			*sign_in,
		],
		_("Open your unit page"),
		secret=secret,
	)


@frappe.whitelist(methods=["GET"])
def draw():
	access.require_committee()
	season = access.active_season()
	names = team_names(season.name)
	out = {
		"format": season.format,
		"confirmed": season.draw_confirmed,
		"group_names": [] if season.format == fixtures.KNOCKOUT else fixtures.group_names(season),
		"teams": fixtures.confirmed_teams(season.name),
		"waiting": frappe.db.count("Yuva Team", {"season": season.name, "status": ["!=", "Confirmed"]}),
		"matches": match_list(season.name),
		"grounds": frappe.get_all("Yuva Ground", pluck="name"),
		"undecided": [],
	}
	for g in fixtures.undecided(season):
		rows = [r for r in fixtures.table(season, g)]
		out["undecided"].append(
			{
				"group": g,
				"teams": [{"name": r["team"], "team_name": names[r["team"]]} for r in rows if r["level"]],
			}
		)
	return out


@frappe.whitelist(methods=["POST"])
def random_draw():
	access.require_committee()
	season = frappe.get_doc("Yuva Season", access.active_season().name)
	fixtures.save_groups(season, fixtures.random_groups(season))
	return draw()


@frappe.whitelist(methods=["POST"])
def set_group(team: str, group: str):
	access.require_committee()
	fixtures.save_groups(access.active_season(), {team: group})
	return draw()


@frappe.whitelist(methods=["POST"])
def confirm_draw():
	access.require_committee()
	season = frappe.get_doc("Yuva Season", access.active_season().name, for_update=True)
	fixtures.confirm_draw(season)
	if season.format == fixtures.GROUPS:
		for t in fixtures.confirmed_teams(season.name):
			mail.to_manager(
				frappe.get_doc("Yuva Team", t.name),
				_("{0} is in Group {1}").format(t.team_name, t.group_name),
				[_("The groups are ready. {0} plays in Group {1}.").format(t.team_name, t.group_name)],
				_("Open the team page"),
			)
	return draw()


@frappe.whitelist(methods=["POST"])
def reopen_draw():
	access.require_committee()
	fixtures.reset_draw(frappe.get_doc("Yuva Season", access.active_season().name))
	return draw()


@frappe.whitelist(methods=["POST"])
def set_lots(order: list[str]):
	"""Record the drawing of lots for teams that are level on everything."""
	access.require_committee()
	season = access.active_season()
	for i, team in enumerate(order):
		if frappe.db.get_value("Yuva Team", team, "season") != season.name:
			frappe.throw(_("This team is not in the season."))
		frappe.db.set_value("Yuva Team", team, "lots_rank", i + 1)
	fixtures.resolve(season)
	return draw()


@frappe.whitelist(methods=["POST"])
def save_match(name: str, kickoff: str | None = None, ground: str | None = None, referee: str | None = None):
	access.require_committee()
	if ground:
		add_named("Yuva Ground", "ground_name", ground)
	doc = frappe.get_doc("Yuva Match", name)
	doc.update({"kickoff": kickoff or None, "ground": ground or None, "referee": referee})
	doc.save()
	return draw()


@frappe.whitelist(methods=["GET"])
def people():
	access.require_committee()
	season = access.active_season()
	scorers = []
	for name in frappe.get_all("Yuva Scorer", {"season": season.name}, order_by="creation", pluck="name"):
		doc = frappe.get_doc("Yuva Scorer", name)
		scorers.append(
			{
				"name": doc.name,
				"email": doc.user,
				"full_name": frappe.db.get_value("User", doc.user, "full_name"),
				"scope": doc.scope,
				"ground": doc.ground,
				"matches": [m.match for m in doc.matches],
			}
		)
	users = frappe.get_all("Has Role", {"role": access.COMMITTEE, "parenttype": "User"}, pluck="parent")
	return {
		"scorers": scorers,
		"committee": frappe.get_all(
			"User", {"name": ["in", users or [""]], "enabled": 1}, ["name", "full_name"]
		),
		"grounds": frappe.get_all("Yuva Ground", pluck="name"),
		"matches": match_list(season.name),
	}


@frappe.whitelist(methods=["POST"])
def add_scorer(full_name: str, email: str):
	access.require_committee()
	season = access.active_season()
	email = frappe.utils.validate_email_address(email.strip().lower(), throw=True)
	user = access.ensure_user(email, full_name, access.SCORER)
	if frappe.db.exists("Yuva Scorer", {"season": season.name, "user": user}):
		frappe.throw(_("This person is already a scorer."))
	frappe.get_doc(doctype="Yuva Scorer", season=season.name, user=user).insert()
	if not access.is_committee(user):
		mail.send(
			email,
			_("You can update the scores"),
			[
				_("The committee added you as a scorer for {0}.").format(season.competition_name),
				mail.first_time(email),
			],
			_("Open the score page"),
			mail.login_url("/score"),
		)
	return people()


@frappe.whitelist(methods=["POST"])
def save_scorer(name: str, scope: str, ground: str | None = None, matches: list[str] | None = None):
	access.require_committee()
	doc = frappe.get_doc("Yuva Scorer", name)
	doc.update({"scope": scope, "ground": ground})
	doc.set("matches", [{"match": m} for m in matches or []])
	doc.save()
	return people()


@frappe.whitelist(methods=["POST"])
def remove_scorer(name: str):
	access.require_committee()
	frappe.delete_doc("Yuva Scorer", name)
	return people()


OLD_ID_FIELDS = ("date_of_birth", "id_type", "id_number", "id_proof")


def old_ids(season):
	"""Members saved while the form still asked for the date of birth and an ID proof."""
	filled = [[f, "is", "set"] for f in OLD_ID_FIELDS]
	return frappe.get_all("Yuva Player", filters={"season": season}, or_filters=filled, pluck="name")


@frappe.whitelist(methods=["POST"])
def delete_old_ids():
	"""Delete the dates of birth, ID numbers and ID files that are not asked for any more."""
	access.require_committee()
	names = old_ids(access.active_season().name)
	for name in names:
		doc = frappe.get_doc("Yuva Player", name)
		if doc.id_proof:
			files.remove(doc, "id_proof", doc.id_proof)
		doc.db_set(dict.fromkeys(OLD_ID_FIELDS))
	return teams()
