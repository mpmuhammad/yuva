import re

import frappe
from frappe import _
from frappe.utils import validate_email_address


def mobile(value):
	value = re.sub(r"[\s-]", "", value or "")
	value = re.sub(r"^(\+91|0)(?=\d{10}$)", "", value)
	if not re.fullmatch(r"[6-9]\d{9}", value):
		frappe.throw(_("Enter a 10-digit mobile number."))
	return value


def email(value):
	return validate_email_address((value or "").strip().lower(), throw=True)


def words(value):
	return " ".join((value or "").split())


def contact(doc, who, title):
	"""Clean the name, phone number and email of one person. All three are there, or none."""
	name, phone, mail = (f"{who}_name", f"{who}_mobile", f"{who}_email")
	values = [words(doc.get(name)), (doc.get(phone) or "").strip(), (doc.get(mail) or "").strip()]
	if any(values) and not all(values):
		frappe.throw(_("Enter the name, phone number and email of the {0}.").format(title))
	doc.set(name, values[0] or None)
	doc.set(phone, mobile(values[1]) if values[1] else None)
	doc.set(mail, email(values[2]) if values[2] else None)
