# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from yuva.league import public_cache

FORMAT_FIELDS = ("format", "number_of_groups", "teams_through", "knockout_level")


class YuvaSeason(Document):
	def validate(self):
		if self.season_number < 1:
			frappe.throw(_("The season number starts at 1."))
		if self.max_teams_per_unit < 1 or self.players_per_team < 1:
			frappe.throw(_("Teams per unit and players per team must be at least 1."))
		if self.max_teams_per_unit > 26:
			frappe.throw(_("A unit can have at most 26 teams."))
		if self.format == "Groups then Knockout":
			if not 1 <= self.number_of_groups <= 16 or self.teams_through < 1:
				frappe.throw(_("Set between 1 and 16 groups, with at least 1 team going through."))
			if not 2 <= self.number_of_groups * self.teams_through <= 32:
				frappe.throw(_("Between 2 and 32 teams in total can go to the knockout."))
		if self.registration_opens and self.registration_closes:
			if getdate(self.registration_opens) > getdate(self.registration_closes):
				frappe.throw(_("Registration must open before it closes."))
		if self.last_match_date and (
			not self.match_date or getdate(self.last_match_date) < getdate(self.match_date)
		):
			frappe.throw(_("The last match date must be after the match date."))
		for field in ("main_color", "second_color"):
			if self.get(field) and not re.fullmatch(r"#[0-9a-fA-F]{6}", self.get(field)):
				frappe.throw(_("Use a colour like #7b2d84."))
		if self.draw_confirmed and any(self.has_value_changed(f) for f in FORMAT_FIELDS):
			frappe.throw(_("The draw is confirmed. Reopen the groups before changing the format."))

	def on_update(self):
		if self.is_active:
			others = frappe.get_all("Yuva Season", {"is_active": 1, "name": ["!=", self.name]}, pluck="name")
			for name in others:
				frappe.db.set_value("Yuva Season", name, "is_active", 0)
		public_cache.clear()

	def registration_state(self):
		if self.draw_confirmed:
			return "closed"
		today = getdate()
		if self.registration_opens and today < getdate(self.registration_opens):
			return "soon"
		if self.registration_closes and today > getdate(self.registration_closes):
			return "closed"
		return "open"
