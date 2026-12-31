"""Unit side: interest, papers, and the link of each team.

Showing interest needs no login. The contact person gets a private link, which opens the unit's
registration until it is approved. Approval makes the login, and everything after it needs that login.
"""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from yuva.league import access, checks, files
from yuva.yuva.doctype.yuva_player.yuva_player import missing

TEAM_FIELDS = ("club_name", "manager_name", "manager_email", "manager_mobile")
CONTACT = ("contact_role", "contact_name", "contact_mobile", "contact_email")
PAYMENT = ("payment_mode", "upi_transaction_no", "cash_given_to")


def check_open():
	season = access.active_season()
	state = access.registration_state(season)
	if state == "soon":
		frappe.throw(_("Registration has not opened yet."))
	if state == "closed":
		frappe.throw(_("Registration is closed. Contact the committee."))
	return season


def basics(season):
	return {
		"registration": access.registration_state(season),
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


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=600, seconds=3600)
def form():
	"""What the open interest form needs. Only the names of the units are public."""
	season = access.active_season()
	sent = frappe.get_all("Yuva Unit Registration", {"season": season.name}, pluck="unit")
	names = frappe.get_all("Yuva Unit", {"enabled": 1}, order_by="unit_name", pluck="name")
	return {**basics(season), "units": [{"name": n, "sent": n in sent} for n in names]}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=600, seconds=3600)
def mine(token: str | None = None):
	"""The unit's registration. The private link opens it until approval, and after that the login does."""
	season = access.active_season()
	doc = access.my_registration(throw=False, token=token)
	if token and doc.status == "Approved":
		email = frappe.db.get_value("Yuva Unit", doc.unit, "email")
		return {"unit": doc.unit, "status": doc.status, "team_count": doc.team_count, "login": email}
	out = basics(season)
	out["unit"] = doc.unit if doc else access.my_unit().name
	if doc:
		out.update(
			{
				f: doc.get(f)
				for f in (
					"status", "team_count", "team_code", *PAYMENT, "fee_status", "affidavit_status",
					"correction_note",
				)
			}
		)  # fmt: skip
		# The files are private, so the page only says that they are here.
		out.update({f: bool(doc.get(f)) for f in ("payment_proof", "affidavit")})
		out["fee_total"] = (season.fee_per_team or 0) * doc.team_count
		out["interest"] = [{f: row.get(f) for f in TEAM_FIELDS} for row in doc.teams]
		out["person"] = {f: doc.get(f) for f in CONTACT}
		out["person_missing"] = not all(out["person"].values())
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
		"members": [{"no": p.jersey_no, "name": p.full_name, "ready": not missing(p)} for p in players],
	}


def can_resize(doc):
	"""The number of teams can change until something is paid or sent, because the fee depends on it."""
	if access.is_manager():
		return doc.status != "Approved"
	sent = doc.upi_transaction_no or doc.payment_proof or doc.cash_given_to or doc.affidavit
	return doc.status == "Interest" and not sent


def set_teams(doc, teams, person=None):
	check_open()
	if doc.status == "Approved":
		frappe.throw(_("Your teams are already approved."))
	if not doc.is_new() and len(teams) != doc.team_count and not can_resize(doc):
		frappe.throw(
			_("You already sent the payment, so the number of teams cannot change. Contact the committee.")
		)
	if person is not None:
		doc.update({f: person.get(f) for f in CONTACT})
	if not all((doc.get(f) or "").strip() for f in CONTACT):
		frappe.throw(_("Enter the position, name, phone number and email of the president or the secretary."))
	doc.set("teams", [{f: row.get(f) for f in TEAM_FIELDS} for row in teams])
	doc.save(ignore_permissions=True)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=100, seconds=3600)
def show_interest(teams: list[dict], person: dict | None = None, token: str | None = None):
	"""Change the contact person, the teams and their managers."""
	set_teams(access.my_registration(token=token), teams, person)
	return mine(token)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=3600)
def send_interest(
	unit: str,
	teams: str,
	person: str,
	payment_mode: str = "UPI",
	upi_transaction_no: str | None = None,
	cash_given_to: str | None = None,
):
	"""The open form in one go: contact person, teams, payment and affidavit. If one part is refused, nothing is saved.

	The papers may come later, but the committee checks only when all of them are here.
	"""
	if not frappe.db.exists("Yuva Unit", {"name": unit, "enabled": 1}):
		frappe.throw(_("Choose your unit."))
	season = check_open()
	if frappe.db.exists("Yuva Unit Registration", {"season": season.name, "unit": unit}):
		frappe.throw(
			_("{0} already sent its interest. Open the link in the email, or contact the committee.").format(
				unit
			)
		)
	rows, person = frappe.parse_json(teams), frappe.parse_json(person)
	if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
		frappe.throw(_("Enter the teams."))
	if not isinstance(person, dict) or not all(isinstance(v, str | None) for v in person.values()):
		frappe.throw(_("Enter the president or the secretary."))
	doc = frappe.new_doc("Yuva Unit Registration", season=season.name, unit=unit)
	set_teams(doc, rows, person)
	set_payment(doc, payment_mode, upi_transaction_no, cash_given_to)
	for field in ("payment_proof", "affidavit"):
		if files.sent(field):
			files.store(doc, field, name=field)
	doc.save(ignore_permissions=True)
	doc.send_receipt()
	return {"token": doc.link_token}


def set_payment(doc, mode, upi_transaction_no, cash_given_to):
	doc.payment_mode = mode
	doc.upi_transaction_no = (upi_transaction_no or "").strip() or None
	doc.cash_given_to = checks.words(cash_given_to) or None


def papers(token=None):
	check_open()
	doc = access.my_registration(token=token)
	if doc.status == "Approved":
		frappe.throw(_("Your papers are already accepted."))
	return doc


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=100, seconds=3600)
def save_payment(
	payment_mode: str,
	upi_transaction_no: str | None = None,
	cash_given_to: str | None = None,
	token: str | None = None,
):
	doc = papers(token)
	if doc.fee_status == "Accepted":
		frappe.throw(_("The fee is already accepted."))
	before = [doc.get(f) for f in PAYMENT]
	set_payment(doc, payment_mode, upi_transaction_no, cash_given_to)
	if payment_mode == "Cash" and not doc.cash_given_to:
		frappe.throw(_("Write the name of the person who received the cash."))
	if before != [doc.get(f) for f in PAYMENT]:
		doc.fee_status = "Pending"
	doc.save(ignore_permissions=True)
	return mine(token)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=100, seconds=3600)
def upload_paper(field: str, token: str | None = None):
	if field not in ("payment_proof", "affidavit"):
		frappe.throw(_("Unknown file."))
	doc = papers(token)
	check = "fee_status" if field == "payment_proof" else "affidavit_status"
	if doc.get(check) == "Accepted":
		frappe.throw(_("This paper is already accepted."))
	files.store(doc, field)
	doc.set(check, "Pending")
	doc.save(ignore_permissions=True)
	return mine(token)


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
