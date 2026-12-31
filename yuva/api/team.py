"""Team side: the page behind a team's link and QR code. There is no sign-in, the secret link opens one team only.

A link can be passed on, so the page never sends back a date of birth, a full phone number, an ID number or a file.
"""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint

from yuva.api.unit import check_open
from yuva.league import access, files
from yuva.yuva.doctype.yuva_player.yuva_player import NEEDED, missing

FIELDS = ("full_name", "date_of_birth", "mobile", "id_type", "id_number", "position", "jersey_size")


def find(token):
	name = frappe.db.get_value("Yuva Team", {"link_token": token}) if len(token or "") == 40 else None
	team = frappe.get_doc("Yuva Team", name) if name else None
	if not team or team.season != access.active_season().name:
		frappe.throw(
			_("This link does not work any more. Ask your unit for a new one."), frappe.PermissionError
		)
	return team


def find_open(token):
	team = find(token)
	if access.is_manager():
		return team
	check_open()
	if frappe.db.get_value("Yuva Unit Registration", team.registration, "status") != "Approved":
		frappe.throw(_("The committee is checking the papers of your unit again. Try later."))
	if team.status not in ("Draft", "Correction"):
		frappe.throw(_("This team is already submitted. Contact the committee to change it."))
	return team


def out(team):
	season = access.active_season()
	state = access.registration_state(season)
	writing = team.status in ("Draft", "Correction")
	members = []
	for p in frappe.get_all(
		"Yuva Player",
		filters={"team": team.name},
		fields=["jersey_no", "full_name", "mobile", "id_type", "is_captain", *NEEDED],
		order_by="jersey_no",
	):
		members.append(
			{
				"no": p.jersey_no,
				"full_name": p.full_name,
				"mobile_end": p.mobile[-2:],
				"id_type": p.id_type,
				"position": p.position,
				"jersey_size": p.jersey_size,
				"is_captain": bool(p.is_captain),
				"photo": bool(p.photo),
				"id_proof": bool(p.id_proof),
				"consent": bool(p.consent),
				"missing": missing(p),
			}
		)
	return {
		"club_name": team.team_name,
		"club_logo": team.club_logo,
		"unit": team.unit,
		"manager_name": team.manager_name,
		"status": team.status,
		"note": team.correction_note,
		"group": team.group_name,
		"size": season.players_per_team,
		"members": members,
		"registration": state,
		"can_submit": writing and state == "open",
		"can_edit": access.is_manager() or (writing and state == "open"),
		"last_date": season.registration_closes,
		"contact": season.committee_contact,
	}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=600, seconds=3600)
def get(token: str):
	return out(find(token))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=300, seconds=3600)
def save_member(token: str, no: int, values: dict):
	"""Add a member, or change the one who has the jersey number `no`. A new member has no number yet: 0.

	When changing, an empty field keeps what is already saved.
	"""
	team = find_open(token)
	name = no and frappe.db.get_value("Yuva Player", {"team": team.name, "jersey_no": no})
	doc = (
		frappe.get_doc("Yuva Player", name)
		if name
		else frappe.new_doc("Yuva Player", team=team.name, jersey_no=no)
	)
	new = {f: values.get(f) for f in FIELDS if values.get(f)}
	if new.get("id_type", doc.id_type) != doc.id_type and not new.get("id_number"):
		frappe.throw(_("Enter the number of the new ID."))
	doc.update(new)
	if values.get("jersey_no"):
		doc.jersey_no = cint(values["jersey_no"])
	doc.consent = int(bool(values.get("consent")))
	if "is_captain" in values:
		doc.is_captain = int(bool(values["is_captain"]))
	doc.save(ignore_permissions=True)
	return out(team)


def member(team, no):
	name = frappe.db.get_value("Yuva Player", {"team": team.name, "jersey_no": no})
	if not name:
		frappe.throw(_("Save the member first."))
	return frappe.get_doc("Yuva Player", name)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=300, seconds=3600)
def upload_file(token: str, no: int, field: str):
	if field not in ("photo", "id_proof"):
		frappe.throw(_("Unknown file."))
	team = find_open(token)
	doc = member(team, no)
	files.store(doc, field)
	doc.save(ignore_permissions=True)
	return out(team)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=100, seconds=3600)
def upload_logo(token: str):
	"""The logo is a public file, because the live pages show it."""
	team = find_open(token)
	files.store(team, "club_logo", private=False)
	team.save(ignore_permissions=True)
	return out(team)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=100, seconds=3600)
def remove_member(token: str, no: int):
	team = find_open(token)
	frappe.delete_doc("Yuva Player", member(team, no).name, ignore_permissions=True, force=True)
	return out(team)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=100, seconds=3600)
def submit(token: str):
	team = find_open(token)
	if team.status not in ("Draft", "Correction"):
		frappe.throw(_("This team is already submitted."))
	team.status = "Submitted"
	team.correction_note = None
	team.save(ignore_permissions=True)
	return out(team)
