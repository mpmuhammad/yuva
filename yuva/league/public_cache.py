"""Public pages are read by many phones at once, so their answers are kept for a few seconds."""

import frappe

SECONDS = 5
PREFIX = "yuva_public"


def get(key, make):
	key = f"{PREFIX}:{key}"
	value = frappe.cache.get_value(key)
	if value is None:
		value = make()
		frappe.cache.set_value(key, value, expires_in_sec=SECONDS)
	return value


def clear():
	frappe.cache.delete_keys(PREFIX)
