"""Use the logo that comes with the app instead of the same logo uploaded as a full page."""

import frappe

UPLOADED = "1001181645"


def execute():
	for season in frappe.get_all("Yuva Season", {"logo": ["like", f"%{UPLOADED}%"]}, pluck="name"):
		frappe.db.set_value("Yuva Season", season, "logo", None)
