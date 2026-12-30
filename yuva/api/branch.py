"""Branch side: interest, papers, teams and players. Every call works only on the caller's own branch."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from yuva.league import access, files, mail

PLAYER_FIELDS = ("full_name", "date_of_birth", "mobile", "id_type", "id_number", "consent")


def check_open():
	season = access.active_season()
	state = season.registration_state()
	if state == "soon":
		frappe.throw(_("Registration has not opened yet."))
	if state == "closed":
		frappe.throw(_("The last date to register has passed. Contact the committee."))
	return season


@frappe.whitelist(allow_guest=True, methods=["GET"])
def branches():
	"""Branches that can still register."""
	season = access.active_season()
	taken = frappe.get_all("Yuva Branch Registration", {"season": season.name}, pluck="branch")
	names = frappe.get_all("Yuva Branch", {"enabled": 1}, order_by="branch_name", pluck="name")
	return [{"name": n, "taken": n in taken} for n in names]


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=3600)
def register(branch: str, secretary_name: str, mobile: str, email: str, team_count: int):
	season = check_open()
	if not frappe.db.get_value("Yuva Branch", branch, "enabled"):
		frappe.throw(_("Choose your branch from the list."))
	if frappe.db.exists("Yuva Branch Registration", {"season": season.name, "branch": branch}):
		frappe.throw(_("This branch is already registered. Sign in, or contact the committee."))
	if frappe.db.exists("Yuva Branch Registration", {"season": season.name, "email": email.strip().lower()}):
		frappe.throw(_("This email is already used by another branch."))
	doc = frappe.get_doc(
		doctype="Yuva Branch Registration",
		season=season.name,
		branch=branch,
		secretary_name=secretary_name,
		mobile=mobile,
		email=email,
		team_count=team_count,
	).insert(ignore_permissions=True)
	mail.to_branch(
		doc,
		_("{0}: registration received").format(branch),
		[
			_("We received the interest of {0} for {1}.").format(branch, season.competition_name),
			_("Next, pay the fee and send the signed affidavit. This link signs you in once, for 24 hours."),
		],
		_("Pay and send the affidavit"),
	)
	return {"email": doc.email}


@frappe.whitelist(methods=["GET"])
def mine():
	doc = access.my_registration()
	season = access.active_season()
	out = {
		f: doc.get(f)
		for f in (
			"name", "branch", "status", "team_count", "team_code", "secretary_name", "mobile", "email",
			"upi_transaction_no", "payment_proof", "affidavit", "fee_status", "affidavit_status", "correction_note",
		)
	}  # fmt: skip
	out["upi_id"] = season.upi_id
	out["fee_per_team"] = season.fee_per_team
	out["fee_total"] = (season.fee_per_team or 0) * doc.team_count
	out["affidavit_format"] = season.affidavit_format
	out["players_per_team"] = season.players_per_team
	out["registration"] = season.registration_state()
	out["last_date"] = season.registration_closes
	out["contact"] = season.committee_contact
	out["teams"] = [team_out(t) for t in frappe.get_all(
		"Yuva Team", {"registration": doc.name}, order_by="team_letter", pluck="name"
	)]  # fmt: skip
	return out


def team_out(name):
	team = frappe.get_doc("Yuva Team", name)
	players = frappe.get_all(
		"Yuva Player",
		filters={"team": name},
		fields=["name", "jersey_no", "photo", "id_proof", *PLAYER_FIELDS],
		order_by="jersey_no",
	)
	for p in players:
		p.missing = [k for k in ("photo", "id_proof", "consent") if not p[k]]
	return {
		"name": team.name,
		"letter": team.team_letter,
		"team_name": team.team_name,
		"status": team.status,
		"note": team.correction_note,
		"group": team.group_name,
		"players": players,
	}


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


def papers():
	check_open()
	doc = access.my_registration()
	if doc.status == "Approved":
		frappe.throw(_("Your papers are already accepted."))
	return doc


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
	check_open()
	registration = access.my_registration()
	team = frappe.get_doc("Yuva Team", name)
	if team.registration != registration.name:
		frappe.throw(_("This team is not yours."), frappe.PermissionError)
	if registration.status != "Approved":
		frappe.throw(_("Team registration opens after your papers are accepted."))
	if team.status not in ("Draft", "Correction"):
		frappe.throw(_("This team is already submitted. Contact the committee to change it."))
	return team


@frappe.whitelist(methods=["POST"])
def save_team_name(team: str, team_name: str):
	doc = my_team(team)
	doc.team_name = " ".join(team_name.split())
	doc.save(ignore_permissions=True)
	return team_out(doc.name)


@frappe.whitelist(methods=["POST"])
def save_player(team: str, jersey_no: int, values: dict):
	doc = my_team(team)
	name = frappe.db.get_value("Yuva Player", {"team": doc.name, "jersey_no": jersey_no})
	player = (
		frappe.get_doc("Yuva Player", name)
		if name
		else frappe.new_doc("Yuva Player", team=doc.name, jersey_no=jersey_no)
	)
	player.update({k: values.get(k) for k in PLAYER_FIELDS})
	player.consent = int(bool(values.get("consent")))
	player.save(ignore_permissions=True)
	return team_out(doc.name)


@frappe.whitelist(methods=["POST"])
def upload_player_file(player: str, field: str):
	if field not in ("photo", "id_proof"):
		frappe.throw(_("Unknown file."))
	doc = my_player(player)
	files.store(doc, field)
	doc.save(ignore_permissions=True)
	return team_out(doc.team)


@frappe.whitelist(methods=["POST"])
def remove_player(player: str):
	doc = my_player(player)
	frappe.delete_doc("Yuva Player", doc.name, ignore_permissions=True, force=True)
	return team_out(doc.team)


def my_player(name):
	team = frappe.db.get_value("Yuva Player", name, "team")
	if not team:
		frappe.throw(_("Player not found."), frappe.DoesNotExistError)
	my_team(team)
	return frappe.get_doc("Yuva Player", name)


@frappe.whitelist(methods=["POST"])
def submit_team(team: str):
	doc = my_team(team)
	doc.status = "Submitted"
	doc.correction_note = None
	doc.save(ignore_permissions=True)
	return team_out(doc.name)
