# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import access, checks


class YuvaUnit(Document):
	def validate(self):
		if not self.email:
			if self.is_new():
				frappe.throw(_("Enter the unit's email. The unit signs in with it."))
			self.user = None
			return
		self.email = checks.email(self.email)
		if self.mobile:
			self.mobile = checks.mobile(self.mobile)
		if frappe.db.exists("Yuva Unit", {"email": self.email, "name": ["!=", self.name or ""]}):
			frappe.throw(_("This email is already used by another unit."))
		if not self.user or self.has_value_changed("email"):
			self.user = access.ensure_user(self.email, self.secretary_name or self.unit_name, access.UNIT)
