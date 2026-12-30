"""Unit side: interest, papers, and the link of each team. Every call works only on the caller's own unit."""

import frappe
from frappe import _

from yuva.league import access, checks, files
from yuva.yuva.doctype.yuva_player.yuva_player import missing

TEAM_FIELDS = ("club_name", "manager_name", "manager_email", "manager_mobile")
OFFICERS = ("president_name", "president_mobile", "president_email", "secretary_name", "secretary_mobile", "secretary_email")  # fmt: skip


def check_open():
	season = access.active_season()
	state = season.registration_state()
	if state == "soon":
		frappe.throw(_("Registration has not opened yet."))
	if state == "closed":
		frappe.throw(_("Registration is closed. Contact the committee."))
	return season


@frappe.whitelist(methods=["GET"])
def mine():
	unit = access.my_unit()
	season = access.active_season()
	out = {
		"unit": unit.name,
		"secretary_name": unit.secretary_name,
		"registration": season.registration_state(),
		"opens": season.registration_opens,
		"last_date": season.registration_closes,
		"contact": season.committee_contact,
		"max_teams": season.max_teams_per_unit,
		"players_per_team": season.players_per_team,
		"fee_per_team": season.fee_per_team,
		"upi_id": season.upi_id,
		"affidavit_format": season.affidavit_format,
		"status": None,
		"officers": dict.fromkeys(OFFICERS),
	}
	doc = access.my_registration(throw=False)
	if doc:
		out["officers"] = {f: doc.get(f) for f in OFFICERS}
	if not out["officers"]["secretary_name"]:
		# The committee already has the secretary's details, so the form starts with them.
		out["officers"].update(
			secretary_name=unit.secretary_name, secretary_mobile=unit.mobile, secretary_email=unit.email
		)
	if doc:
		out.update(
			{
				f: doc.get(f)
				for f in (
					"status", "team_count", "team_code", "upi_transaction_no", "payment_proof", "affidavit",
					"fee_status", "affidavit_status", "correction_note",
				)
			}
		)  # fmt: skip
		out["fee_total"] = (season.fee_per_team or 0) * doc.team_count
		out["interest"] = [{f: row.get(f) for f in TEAM_FIELDS} for row in doc.teams]
		out["officers_missing"] = not all(doc.get(f) for f in OFFICERS)
		out["can_change"] = doc.status != "Approved"
		out["can_resize"] = can_resize(doc)
		out["teams"] = [
			team_out(frappe.get_doc("Yuva Team", t))
			for t in frappe.get_all(
				"Yuva Team", {"registration": doc.name}, order_by="team_letter", pluck="name"
			)
		]
	return out


def team_out(team):
	players = team.players()
	ready = sum(1 for p in players if not missing(p))
	return {
		"name": team.name,
		"club_name": team.team_name,
		"club_logo": team.club_logo,
		"status": team.status,
		"note": team.correction_note,
		"group": team.group_name,
		"manager_name": team.manager_name,
		"manager_email": team.manager_email,
		"manager_mobile": team.manager_mobile,
		"link": team.link(),
		"ready": ready,
		"members": [p.full_name for p in players],
	}


def can_resize(doc):
	"""The number of teams can change until something is paid or sent, because the fee depends on it."""
	return doc.status == "Interest" and not (doc.upi_transaction_no or doc.payment_proof or doc.affidavit)


def set_teams(teams, officers=None):
	season = check_open()
	unit = access.my_unit()
	doc = access.my_registration(throw=False) or frappe.new_doc(
		"Yuva Unit Registration", season=season.name, unit=unit.name
	)
	if doc.status == "Approved":
		frappe.throw(_("Your teams are already approved."))
	if not doc.is_new() and len(teams) != doc.team_count and not can_resize(doc):
		frappe.throw(
			_("You already sent the payment, so the number of teams cannot change. Contact the committee.")
		)
	if officers is not None:
		doc.update({f: officers.get(f) for f in OFFICERS})
	if not all((doc.get(f) or "").strip() for f in OFFICERS):
		frappe.throw(_("Enter the name, phone number and email of the president and the secretary."))
	doc.set("teams", [{f: row.get(f) for f in TEAM_FIELDS} for row in teams])
	doc.save(ignore_permissions=True)
	return doc


@frappe.whitelist(methods=["POST"])
def show_interest(teams: list[dict], officers: dict | None = None):
	"""Save or change the president, the secretary, the teams and their managers."""
	set_teams(teams, officers)
	return mine()


@frappe.whitelist(methods=["POST"])
def send_interest(teams: str, officers: str, upi_transaction_no: str | None = None):
	"""The first form in one go: president and secretary, teams, payment and affidavit. If one part is refused, nothing is saved.

	The papers may come later, but the committee checks only when all of them are here.
	"""
	if access.my_registration(throw=False):
		frappe.throw(_("Your unit already sent its interest. Open the page again."))
	rows = frappe.parse_json(teams)
	if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
		frappe.throw(_("Enter the teams."))
	people = frappe.parse_json(officers)
	if not isinstance(people, dict) or not all(isinstance(v, str | None) for v in people.values()):
		frappe.throw(_("Enter the president and the secretary."))
	doc = set_teams(rows, people)
	doc.upi_transaction_no = (upi_transaction_no or "").strip() or None
	for field in ("payment_proof", "affidavit"):
		if files.sent(field):
			files.store(doc, field, name=field)
	doc.save(ignore_permissions=True)
	return mine()


def papers():
	check_open()
	doc = access.my_registration()
	if doc.status == "Approved":
		frappe.throw(_("Your papers are already accepted."))
	return doc


@frappe.whitelist(methods=["POST"])
def save_payment(upi_transaction_no: str):
	doc = papers()
	if doc.fee_status == "Accepted":
		frappe.throw(_("The fee is already accepted."))
	if doc.upi_transaction_no != upi_transaction_no.strip():
		doc.upi_transaction_no = upi_transaction_no
		doc.fee_status = "Pending"
	doc.save(ignore_permissions=True)
	return mine()


@frappe.whitelist(methods=["POST"])
def upload_paper(field: str):
	if field not in ("payment_proof", "affidavit"):
		frappe.throw(_("Unknown file."))
	doc = papers()
	check = "fee_status" if field == "payment_proof" else "affidavit_status"
	if doc.get(check) == "Accepted":
		frappe.throw(_("This paper is already accepted."))
	files.store(doc, field)
	doc.set(check, "Pending")
	doc.save(ignore_permissions=True)
	return mine()


def my_team(name):
	registration = access.my_registration()
	team = frappe.get_doc("Yuva Team", name)
	if team.registration != registration.name:
		frappe.throw(_("This team is not yours."), frappe.PermissionError)
	return team


@frappe.whitelist(methods=["POST"])
def set_manager(team: str, manager_name: str, manager_email: str, manager_mobile: str):
	"""Change the manager. A new manager gets a new link, and the old link stops working.

	The first manager of a team gets the link that the unit already has.
	"""
	doc = my_team(team)
	if not checks.words(manager_name):
		frappe.throw(_("Enter the manager name."))
	had = doc.manager_email
	changed = checks.email(manager_email) != had
	doc.update(
		{
			"manager_name": checks.words(manager_name),
			"manager_email": manager_email,
			"manager_mobile": manager_mobile,
		}
	)
	if changed and had:
		doc.new_link()
	doc.save(ignore_permissions=True)
	if changed:
		doc.send_link()
	return mine()


@frappe.whitelist(methods=["POST"])
def new_link(team: str):
	doc = my_team(team)
	doc.new_link()
	doc.save(ignore_permissions=True)
	doc.send_link()
	return mine()


@frappe.whitelist(methods=["POST"])
def email_link(team: str):
	my_team(team).send_link()
	return {"ok": True}
