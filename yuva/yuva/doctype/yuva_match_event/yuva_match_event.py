# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import scoring


class YuvaMatchEvent(Document):
	def validate(self):
		teams = frappe.db.get_value("Yuva Match", self.match, ["team_a", "team_b"])
		if self.team not in teams:
			frappe.throw(_("This team is not in the match."))
		if self.event_type == "Own Goal":
			self.player = None
		elif not self.player or frappe.db.get_value("Yuva Player", self.player, "team") != self.team:
			frappe.throw(_("Choose a player of this team."))

	def on_update(self):
		scoring.recount(self.match)

	def after_delete(self):
		if frappe.db.exists("Yuva Match", self.match):
			scoring.recount(self.match)
