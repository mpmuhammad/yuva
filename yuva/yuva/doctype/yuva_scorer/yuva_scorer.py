# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import access


class YuvaScorer(Document):
	def before_insert(self):
		user = frappe.get_doc("User", self.user)
		if access.SCORER not in frappe.get_roles(user.name):
			access.give_role(user, access.SCORER)

	def validate(self):
		if self.scope == "One ground" and not self.ground:
			frappe.throw(_("Choose the ground."))
		if self.scope != "One ground":
			self.ground = None
		if self.scope != "Chosen matches":
			self.matches = []
