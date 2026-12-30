"""Unit side: interest, papers, and the link of each team. Every call works only on the caller's own unit."""

import frappe
from frappe import _

from yuva.league import access, checks, files

TEAM_FIELDS = ("club_name", "manager_name", "manager_email", "manager_mobile")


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
	}
	doc = access.my_registration(throw=False)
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
		out["can_change"] = can_change(doc)
		out["teams"] = [
			team_out(frappe.get_doc("Yuva Team", t))
			for t in frappe.get_all(
				"Yuva Team", {"registration": doc.name}, order_by="team_letter", pluck="name"
			)
		]
	return out


def team_out(team):
	players = team.players()
	ready = sum(1 for p in players if p.photo and p.id_proof and p.consent)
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


def can_change(doc):
	"""Teams can change until something is paid or sent, because the fee depends on them."""
	return doc.status == "Interest" and not (doc.upi_transaction_no or doc.payment_proof or doc.affidavit)


@frappe.whitelist(methods=["POST"])
def show_interest(teams: list[dict]):
	season = check_open()
	unit = access.my_unit()
	doc = access.my_registration(throw=False) or frappe.new_doc(
		"Yuva Unit Registration", season=season.name, unit=unit.name
	)
	if not doc.is_new() and not can_change(doc):
		frappe.throw(_("You already started paying, so the teams cannot change. Contact the committee."))
	doc.set("teams", [{f: row.get(f) for f in TEAM_FIELDS} for row in teams])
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
	"""Change the manager. A new manager gets a new link, and the old link stops working."""
	doc = my_team(team)
	if not checks.words(manager_name):
		frappe.throw(_("Enter the manager name."))
	changed = checks.email(manager_email) != doc.manager_email
	doc.update(
		{
			"manager_name": checks.words(manager_name),
			"manager_email": manager_email,
			"manager_mobile": manager_mobile,
		}
	)
	if changed:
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
