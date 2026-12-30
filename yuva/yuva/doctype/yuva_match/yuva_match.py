# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from yuva.league import public_cache


class YuvaMatch(Document):
	def on_update(self):
		public_cache.clear()

	def on_trash(self):
		for name in frappe.get_all("Yuva Match Event", {"match": self.name}, pluck="name"):
			frappe.delete_doc("Yuva Match Event", name, ignore_permissions=True, force=True)
		public_cache.clear()
