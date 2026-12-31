"""A unit gives one contact person now, the president or the secretary, instead of both."""

import frappe


def execute():
	table = "Yuva Unit Registration"
	have = frappe.db.get_table_columns(table)
	# The secretary comes first, because the login of the unit was made from that email.
	for who in ("secretary", "president"):
		if f"{who}_email" not in have:
			continue
		frappe.db.sql(
			f"""update `tab{table}` set contact_role = %s, contact_name = {who}_name,
			contact_mobile = {who}_mobile, contact_email = {who}_email
			where ifnull(contact_email, '') = '' and ifnull({who}_email, '') != ''""",
			who.title(),
		)
