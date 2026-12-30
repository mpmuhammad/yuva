"""Contact details moved from the registration to the unit, and each team now has a manager and its own link."""

import frappe

OLD = ("secretary_name", "email", "mobile", "user")


def execute():
	have = frappe.db.get_table_columns("Yuva Unit Registration")
	if not set(OLD) <= set(have):
		return
	rows = frappe.db.sql(
		"select name, unit, status, team_count, secretary_name, email, mobile, `user` "
		"from `tabYuva Unit Registration` order by creation",
		as_dict=True,
	)
	for r in rows:
		# The latest registration of a unit wins.
		frappe.db.set_value("Yuva Unit", r.unit, {k: r[k] for k in OLD}, update_modified=False)
		if not frappe.db.exists("Yuva Registration Team", {"parent": r.name}):
			_add_teams(r)
		manager = {"manager_name": r.secretary_name, "manager_email": r.email, "manager_mobile": r.mobile}
		for team in frappe.get_all(
			"Yuva Team", {"registration": r.name, "link_token": ["is", "not set"]}, pluck="name"
		):
			values = {**manager, "link_token": frappe.generate_hash(length=40)}
			frappe.db.set_value("Yuva Team", team, values, update_modified=False)


def _add_teams(r):
	names = frappe.get_all("Yuva Team", {"registration": r.name}, order_by="team_letter", pluck="team_name")
	for i in range(r.team_count or 1):
		club = (
			names[i]
			if i < len(names)
			else (f"{r.unit} {'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[i]}" if r.team_count > 1 else r.unit)
		)
		frappe.get_doc(
			doctype="Yuva Registration Team",
			parent=r.name,
			parenttype="Yuva Unit Registration",
			parentfield="teams",
			idx=i + 1,
			club_name=club[:40],
			manager_name=r.secretary_name,
			manager_email=r.email,
			manager_mobile=r.mobile,
		).db_insert()
