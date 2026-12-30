import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from yuva.league import access, mail


@frappe.whitelist(allow_guest=True, methods=["GET"])
def me():
	"""Who is signed in, and which parts of the app they may open."""
	user = frappe.session.user
	if user == "Guest":
		return {"user": None}
	season = access.active_season(throw=False)
	has = lambda doctype: bool(season and frappe.db.exists(doctype, {"season": season.name, "user": user}))  # noqa: E731
	return {
		"user": user,
		"full_name": frappe.db.get_value("User", user, "full_name"),
		"committee": access.is_committee(),
		"scorer": access.is_committee() or has("Yuva Scorer"),
		"unit": bool(frappe.db.exists("Yuva Unit", {"user": user, "enabled": 1})),
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=3600)
def send_link(email: str):
	"""Email a sign-in link. The answer is the same for unknown emails, so nobody can test who is registered."""
	email = email.strip().lower()
	season = access.active_season(throw=False)
	user = frappe.db.get_value("User", {"email": email, "enabled": 1})
	if user and not access.is_committee(user) and not _too_many(user):
		to = None
		if frappe.db.exists("Yuva Unit", {"user": user, "enabled": 1}):
			to = "/league/unit"
		elif season and frappe.db.exists("Yuva Scorer", {"season": season.name, "user": user}):
			to = "/league/score"
		if to:
			mail.send(
				email,
				_("Your sign-in link"),
				[_("Use this link to sign in. It works once, for 24 hours.")],
				_("Sign in"),
				mail.sign_in_link(user, to),
			)
	return {"ok": True}


def _too_many(user):
	"""At most 5 links an hour to one person, whoever asks for them."""
	key = f"yuva_link_count:{user}"
	count = (frappe.cache.get_value(key) or 0) + 1
	frappe.cache.set_value(key, count, expires_in_sec=3600)
	return count > 5


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=60, seconds=3600)
def use_link(key: str):
	cache_key = f"yuva_sign_in:{key}"
	data = frappe.cache.get_value(cache_key)
	if not data:
		frappe.throw(
			_("This link was already used or is too old. Ask for a new one."), frappe.PermissionError
		)
	frappe.cache.delete_value(cache_key)
	# Links sign in units and scorers only. The committee signs in with a password.
	if access.is_committee(data["user"]):
		frappe.throw(_("Committee members sign in with their password."), frappe.PermissionError)
	frappe.local.login_manager.login_as(data["user"])
	return {"to": data["to"]}
