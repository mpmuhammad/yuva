# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_url

from yuva.league import checks, mail, public_cache


class YuvaTeam(Document):
	def validate(self):
		if self.manager_email:
			self.manager_email = checks.email(self.manager_email)
		if self.manager_mobile:
			self.manager_mobile = checks.mobile(self.manager_mobile)
		self.link_token = self.link_token or frappe.generate_hash(length=40)
		if self.status in ("Submitted", "Confirmed"):
			self.check_complete()
		if self.has_value_changed("status") and not self.is_new():
			if frappe.db.get_value("Yuva Season", self.season, "draw_confirmed"):
				frappe.throw(_("The draw is confirmed, so the teams cannot change now."))

	def link(self):
		return get_url(f"/league/team/{self.link_token}")

	def new_link(self):
		"""Replace the link. The old link and its QR code stop working at once."""
		self.link_token = frappe.generate_hash(length=40)

	def send_link(self):
		mail.to_manager(
			self,
			_("{0}: add your team members").format(self.team_name),
			[
				_("You are the manager of {0}, from {1}.").format(self.team_name, self.unit),
				_(
					"Use this link to add the members. Share it only with your team: anyone who has it can add members."
				),
			],
			_("Add team members"),
		)

	def players(self):
		return frappe.get_all(
			"Yuva Player",
			filters={"team": self.name},
			fields=["name", "jersey_no", "full_name", "photo", "id_proof", "consent"],
			order_by="jersey_no",
		)

	def check_complete(self):
		if not (self.team_name or "").strip():
			frappe.throw(_("Give the club a name."))
		if frappe.db.exists(
			"Yuva Team", {"season": self.season, "team_name": self.team_name, "name": ["!=", self.name]}
		):
			frappe.throw(_("Another team already has the name {0}.").format(self.team_name))
		need = frappe.db.get_value("Yuva Season", self.season, "players_per_team")
		ready = sum(1 for p in self.players() if p.photo and p.id_proof and p.consent)
		if ready != need or len(self.players()) != need:
			frappe.throw(_("The team needs {0} complete members. {1} are ready.").format(need, ready))

	def on_update(self):
		public_cache.clear()
		before = self.get_doc_before_save()
		if not before or before.status == self.status:
			return
		if self.status == "Submitted":
			mail.to_committee(
				_("{0}: member IDs to check").format(self.team_name),
				[_("{0} of {1} is submitted.").format(self.team_name, self.unit)],
				"/league/committee/teams",
			)
		elif self.status == "Confirmed":
			text = [_("The committee checked the member IDs. {0} is in the draw.").format(self.team_name)]
			mail.to_manager(self, _("{0} is confirmed").format(self.team_name), text, _("Open the team page"))
			mail.to_unit(self.unit, _("{0} is confirmed").format(self.team_name), text)
		elif self.status == "Correction":
			text = [
				_("The committee checked the members and asks you to correct this:"),
				self.correction_note,
			]
			mail.to_manager(
				self, _("{0}: one thing to correct").format(self.team_name), text, _("Correct it")
			)
			mail.to_unit(self.unit, _("{0}: one thing to correct").format(self.team_name), text)
