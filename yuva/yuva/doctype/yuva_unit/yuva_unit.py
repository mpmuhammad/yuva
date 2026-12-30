# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import access, checks


class YuvaUnit(Document):
	def validate(self):
		if not self.email:
			self.user = None
			return
		self.email = checks.email(self.email)
		if self.mobile:
			self.mobile = checks.mobile(self.mobile)
		if frappe.db.exists("Yuva Unit", {"email": self.email, "name": ["!=", self.name or ""]}):
			frappe.throw(_("This email is already used by another unit."))
		if self.user and self.has_value_changed("email"):
			self.make_user()

	def make_user(self):
		self.user = access.ensure_user(self.email, self.secretary_name or self.unit_name, access.UNIT)

	def give_login(self, registration):
		"""A unit needs no login to show interest. It gets one from the contact person's email, on approval."""
		if registration.contact_email:
			self.secretary_name = registration.contact_name
			self.mobile = registration.contact_mobile
			self.email = registration.contact_email
		if not self.email:
			frappe.throw(_("The contact person's email is missing. Ask the unit to add it first."))
		self.make_user()
		self.save(ignore_permissions=True)
