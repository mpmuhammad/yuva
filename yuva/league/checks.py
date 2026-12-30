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
