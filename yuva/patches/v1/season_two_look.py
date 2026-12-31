"""The colours of the new logo, and what the Season 2 poster says, where the season has nothing yet."""

import frappe

POSTER = {
	"match_date": "2027-01-30",
	"last_match_date": "2027-01-31",
	"ground": "Paingottayi",
	"run_by": "MYL Thiruvallur",
}

# The same logo, sent as a page with wide white edges. The app now has it trimmed, without a background.
OLD_LOGO = "WhatsApp Image 2026-12-30 at 20.15.40"


def execute():
	name = frappe.db.get_value("Yuva Season", {"is_active": 1, "season_number": 2})
	if not name:
		return
	values = {"main_color": "#7b2d84", "second_color": "#ffc20a"}
	logo = frappe.db.get_value("Yuva Season", name, "logo") or ""
	if OLD_LOGO in logo:
		values["logo"] = None
	season = frappe.db.get_value("Yuva Season", name, list(POSTER), as_dict=True)
	# A date that the committee chose stays as it is.
	poster = POSTER if not season.match_date else {k: POSTER[k] for k in ("ground", "run_by")}
	values.update({k: v for k, v in poster.items() if not season[k]})
	if values.get("ground") and not frappe.db.exists("Yuva Ground", values["ground"]):
		frappe.get_doc(doctype="Yuva Ground", ground_name=values["ground"]).insert(ignore_permissions=True)
	frappe.db.set_value("Yuva Season", name, values)
