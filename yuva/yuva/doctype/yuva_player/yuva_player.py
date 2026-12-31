# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from yuva.league import checks, public_cache

ID_RULES = {
	"Aadhaar": (r"\d{4}", "Enter only the last 4 digits of the Aadhaar number."),
	"Voter ID": (r"[A-Z]{3}\d{7}", "A voter ID number has 3 letters and 7 digits."),
	"Driving Licence": (r"[A-Z]{2}\d{13}", "A driving licence number has 2 letters and 13 digits."),
	"School or College ID": (r"[A-Z0-9/.]{1,30}", "Enter the number on the ID card."),
}


PAPERS = ("photo", "id_proof", "consent")
NEEDED = ("position", "jersey_size", *PAPERS)


def missing(player, needed=NEEDED):
	"""What a member still needs before the team can be submitted."""
	return [f for f in needed if not player.get(f)]


def plain(name):
	return re.sub(r"[^\w]", "", (name or "").casefold())


class YuvaPlayer(Document):
	def validate(self):
		self.full_name = checks.words(self.full_name)
		self.mobile = checks.mobile(self.mobile)
		if getdate(self.date_of_birth) >= getdate():
			frappe.throw(_("Check the date of birth."))
		self.check_id()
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

	def check_id(self):
		number = re.sub(r"[\s-]", "", (self.id_number or "").upper())
		pattern, message = ID_RULES[self.id_type]
		if not re.fullmatch(pattern, number):
			frappe.throw(_(message))
		self.id_number = number

	def check_duplicate(self):
		others = frappe.get_all(
			"Yuva Player",
			filters={"season": self.season, "name": ["!=", self.name or ""]},
			or_filters={"date_of_birth": self.date_of_birth, "id_number": self.id_number},
			fields=["full_name", "date_of_birth", "id_type", "id_number"],
		)
		for o in others:
			same_birth = getdate(o.date_of_birth) == getdate(self.date_of_birth)
			same_id = (o.id_type, o.id_number) == (self.id_type, self.id_number)
			# Four Aadhaar digits, or a school roll number, can belong to two different people.
			if self.id_type in ("Aadhaar", "School or College ID"):
				same_id = same_id and same_birth
			if same_id or (same_birth and plain(o.full_name) == plain(self.full_name)):
				frappe.throw(_("This player is already registered this season."))

	def on_update(self):
		if self.is_captain:
			others = {"team": self.team, "is_captain": 1, "name": ["!=", self.name]}
			frappe.db.set_value("Yuva Player", others, "is_captain", 0)
		public_cache.clear()
