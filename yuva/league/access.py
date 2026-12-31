import secrets

import frappe
from frappe import _
from frappe.utils.password import update_password

COMMITTEE = "Match Committee"
SCORER = "Match Scorer"
UNIT = "Unit Representative"


def is_committee(user=None):
	roles = frappe.get_roles(user or frappe.session.user)
	return COMMITTEE in roles or "System Manager" in roles


def is_manager():
	"""A System Manager can also work for a unit or a team, and after the last date."""
	return "System Manager" in frappe.get_roles()


def registration_state(season):
	"""For a System Manager registration stays open until the draw."""
	return "open" if is_manager() and not season.draw_confirmed else season.registration_state()


def require_committee():
	if not is_committee():
		frappe.throw(_("Only the match committee can do this."), frappe.PermissionError)


def active_season(throw=True):
	name = frappe.db.get_value("Yuva Season", {"is_active": 1})
	if not name:
		if throw:
			frappe.throw(_("No season is active yet."), frappe.DoesNotExistError)
		return None
	return frappe.get_cached_doc("Yuva Season", name)


def my_unit():
	"""The unit whose user is signed in."""
	name = None
	if frappe.session.user != "Guest":
		name = frappe.db.get_value("Yuva Unit", {"user": frappe.session.user, "enabled": 1})
	if not name:
		frappe.throw(_("Sign in with the email of your unit."), frappe.PermissionError)
	return frappe.get_doc("Yuva Unit", name)


def my_registration(throw=True, token=None):
	"""This season's registration: the one behind a private link, or the one of the signed-in unit."""
	if token:
		values = {"link_token": token, "season": active_season().name}
		name = frappe.db.get_value("Yuva Unit Registration", values) if len(token) == 40 else None
		if not name:
			frappe.throw(
				_("This link does not work any more. Contact the committee."), frappe.PermissionError
			)
		return frappe.get_doc("Yuva Unit Registration", name)
	name = frappe.db.get_value(
		"Yuva Unit Registration", {"season": active_season().name, "unit": my_unit().name}
	)
	if not name:
		if throw:
			frappe.throw(_("Show interest first."))
		return None
	return frappe.get_doc("Yuva Unit Registration", name)


def scorer_rule(season):
	if frappe.session.user == "Guest":
		return None
	name = frappe.db.get_value("Yuva Scorer", {"season": season, "user": frappe.session.user})
	return frappe.get_cached_doc("Yuva Scorer", name) if name else None


def can_score(match):
	if is_committee():
		return True
	rule = scorer_rule(match.season)
	if not rule:
		return False
	if rule.scope == "All matches":
		return True
	if rule.scope == "One ground":
		return bool(rule.ground) and rule.ground == match.ground
	return match.name in {row.match for row in rule.matches}


def require_scorer(match):
	if not can_score(match):
		frappe.throw(_("This match is not given to you."), frappe.PermissionError)


def give_role(user, role):
	user.append("roles", {"role": role})
	user.save(ignore_permissions=True)


def new_password(user, again=False):
	"""Give a website user a first password and return it. Only its hash is stored, so it can be emailed only now.

	A password that is already there stays, and the answer is None. `again` replaces the password
	of a person who never signed in, because the first email may be lost. A desk user is never changed.
	"""
	found = frappe.db.get_value("User", user, ["user_type", "last_login", "last_active"], as_dict=True)
	if found.user_type != "Website User" or found.last_login or found.last_active:
		return None
	saved = frappe.db.sql(
		"select name from `__Auth` where doctype = 'User' and name = %s and fieldname = 'password'", user
	)
	if saved and not again:
		return None
	# Three groups of four, without letters and numbers that look alike.
	letters = "abcdefghjkmnpqrstuvwxyz23456789"
	password = "-".join("".join(secrets.choice(letters) for _i in range(4)) for _g in range(3))
	update_password(user, password)
	return password


def ensure_user(email, full_name, role):
	"""Find or create the website user for this email and give it one of the app's roles."""
	name = frappe.db.get_value("User", {"email": email})
	if name:
		user = frappe.get_doc("User", name)
		if not user.enabled:
			frappe.throw(_("This email cannot be used. Contact the committee."))
		if role not in [r.role for r in user.roles]:
			give_role(user, role)
		return name
	user = frappe.get_doc(
		doctype="User",
		email=email,
		first_name=full_name,
		user_type="Website User",
		send_welcome_email=0,
		roles=[{"role": role}],
	)
	user.flags.no_welcome_mail = True
	return user.insert(ignore_permissions=True).name
