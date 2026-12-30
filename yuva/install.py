import frappe

ROLES = {"Match Committee": 1, "Match Scorer": 0, "Branch Representative": 0}


def make_roles():
	for role, desk_access in ROLES.items():
		if not frappe.db.exists("Role", role):
			frappe.get_doc(doctype="Role", role_name=role, desk_access=desk_access).insert(
				ignore_permissions=True
			)


def after_install():
	make_roles()
