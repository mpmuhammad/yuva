import frappe

from yuva.league import access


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
