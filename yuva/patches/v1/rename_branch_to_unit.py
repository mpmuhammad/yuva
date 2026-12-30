"""The first version called a unit a branch. Rename the DocTypes, the role and the columns, and keep every record."""

import frappe

DOCTYPES = {"Yuva Branch": "Yuva Unit", "Yuva Branch Registration": "Yuva Unit Registration"}
COLUMNS = {
	"Yuva Unit": {"branch_name": "unit_name"},
	"Yuva Unit Registration": {"branch": "unit"},
	"Yuva Team": {"branch": "unit"},
	"Yuva Season": {"max_teams_per_branch": "max_teams_per_unit"},
}


def execute():
	for old, new in DOCTYPES.items():
		if frappe.db.exists("DocType", old) and not frappe.db.exists("DocType", new):
			frappe.rename_doc("DocType", old, new, force=True)
	for doctype, columns in COLUMNS.items():
		if not frappe.db.table_exists(doctype):
			continue
		have = frappe.db.get_table_columns(doctype)
		for old, new in columns.items():
			if old in have and new not in have:
				frappe.db.rename_column(doctype, old, new)
	old, new = "Branch Representative", "Unit Representative"
	if frappe.db.exists("Role", old):
		if frappe.db.exists("Role", new):
			frappe.rename_doc("Role", old, new, force=True, merge=True)
		else:
			frappe.rename_doc("Role", old, new, force=True)
