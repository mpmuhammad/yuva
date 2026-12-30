# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import mail, public_cache


class YuvaTeam(Document):
	def validate(self):
		if self.status in ("Submitted", "Confirmed"):
			self.check_complete()
		if self.has_value_changed("status") and not self.is_new():
			if frappe.db.get_value("Yuva Season", self.season, "draw_confirmed"):
				frappe.throw(_("The draw is confirmed, so the teams cannot change now."))

	def players(self):
		return frappe.get_all(
			"Yuva Player",
			filters={"team": self.name},
			fields=["name", "jersey_no", "full_name", "photo", "id_proof", "consent"],
			order_by="jersey_no",
		)

	def check_complete(self):
		if not (self.team_name or "").strip():
			frappe.throw(_("Give the team a name."))
		if frappe.db.exists(
			"Yuva Team", {"season": self.season, "team_name": self.team_name, "name": ["!=", self.name]}
		):
			frappe.throw(_("Another team already has the name {0}.").format(self.team_name))
		need = frappe.db.get_value("Yuva Season", self.season, "players_per_team")
		ready = sum(1 for p in self.players() if p.photo and p.id_proof and p.consent)
		if ready != need or len(self.players()) != need:
			frappe.throw(_("The team needs {0} complete players. {1} are ready.").format(need, ready))

	def on_update(self):
		public_cache.clear()
		before = self.get_doc_before_save()
		if not before or before.status == self.status:
			return
		registration = frappe.get_doc("Yuva Branch Registration", self.registration)
		if self.status == "Submitted":
			mail.to_committee(
				_("{0}: player IDs to check").format(self.team_name),
				[_("{0} of {1} is submitted.").format(self.team_name, self.branch)],
				"/league/committee/teams",
			)
		elif self.status == "Confirmed":
			mail.to_branch(
				registration,
				_("{0} is confirmed").format(self.team_name),
				[_("The committee checked the player IDs. {0} is in the draw.").format(self.team_name)],
			)
		elif self.status == "Correction":
			mail.to_branch(
				registration,
				_("{0}: one thing to correct").format(self.team_name),
				[_("The committee checked the players and asks you to correct this:"), self.correction_note],
				_("Correct it"),
			)
