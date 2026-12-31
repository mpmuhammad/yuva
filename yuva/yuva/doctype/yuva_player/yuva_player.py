# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import checks, public_cache

# What a member needs before the team can be submitted. `consent` is the tick box about the original ID.
NEEDED = ("jersey_size", "consent")


def missing(player, needed=NEEDED):
	"""What a member still needs before the team can be submitted."""
	return [f for f in needed if not player.get(f)]


def plain(name):
	return re.sub(r"[^\w]", "", (name or "").casefold())


class YuvaPlayer(Document):
	def validate(self):
		self.full_name = checks.words(self.full_name)
		self.mobile = checks.mobile(self.mobile) if self.mobile else None
		team = frappe.db.get_value("Yuva Team", self.team, ["season", "status"], as_dict=True)
		self.season = team.season
		need = frappe.get_cached_value("Yuva Season", self.season, "players_per_team")
		if not 1 <= self.jersey_no <= 99:
			frappe.throw(_("Choose a jersey number from 1 to 99."))
		if self.is_new() and frappe.db.count("Yuva Player", {"team": self.team}) >= need:
			frappe.throw(_("The team already has {0} members.").format(need))
		same = {"team": self.team, "jersey_no": self.jersey_no, "name": ["!=", self.name or ""]}
		if frappe.db.exists("Yuva Player", same):
			frappe.throw(_("Jersey number {0} is already taken in this team.").format(self.jersey_no))
		self.check_duplicate()

	def check_duplicate(self):
		"""Two people can have the same name, so another team is refused only with the same mobile number too."""
		others = frappe.get_all(
			"Yuva Player",
			filters={"season": self.season, "name": ["!=", self.name or ""]},
			fields=["full_name", "team", "mobile"],
		)
		for o in others:
			if plain(o.full_name) != plain(self.full_name):
				continue
			if self.mobile and o.mobile == self.mobile:
				frappe.throw(_("This player is already registered this season."))
			if o.team == self.team and not (self.mobile and o.mobile):
				frappe.throw(
					_(
						"{0} is already in this team. If this is another person, add an initial or a house name."
					).format(o.full_name)
				)

	def on_update(self):
		if self.is_captain:
			others = {"team": self.team, "is_captain": 1, "name": ["!=", self.name]}
			frappe.db.set_value("Yuva Player", others, "is_captain", 0)
		public_cache.clear()
