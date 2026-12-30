# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import checks, mail


class YuvaUnitRegistration(Document):
	def validate(self):
		self.check_teams()
		self.check_transaction()
		self.set_status()

	def check_teams(self):
		limit = frappe.get_cached_value("Yuva Season", self.season, "max_teams_per_unit")
		if not 1 <= len(self.teams) <= limit:
			frappe.throw(_("A unit can enter {0} teams at most.").format(limit))
		names = []
		for row in self.teams:
			row.club_name = checks.words(row.club_name)
			row.manager_name = checks.words(row.manager_name)
			row.manager_email = checks.email(row.manager_email)
			row.manager_mobile = checks.mobile(row.manager_mobile)
			if not row.club_name or not row.manager_name:
				frappe.throw(_("Enter the club name and the manager name of every team."))
			taken = frappe.db.sql(
				"""select t.name from `tabYuva Registration Team` t
				join `tabYuva Unit Registration` r on r.name = t.parent
				where r.season = %s and r.name != %s and t.club_name = %s limit 1""",
				(self.season, self.name or "", row.club_name),
			)
			if taken or row.club_name.casefold() in names:
				frappe.throw(_("Another team already has the name {0}.").format(row.club_name))
			names.append(row.club_name.casefold())
		self.team_count = len(self.teams)
		opened = frappe.db.count("Yuva Team", {"registration": self.name}) if self.name else 0
		if opened and opened != self.team_count:
			frappe.throw(_("The teams are already open, so their number cannot change."))

	def check_transaction(self):
		if not self.upi_transaction_no:
			return
		self.upi_transaction_no = self.upi_transaction_no.strip()
		if not re.fullmatch(r"\d{12}", self.upi_transaction_no):
			frappe.throw(_("The UPI transaction number has 12 digits."))
		if frappe.db.exists(
			"Yuva Unit Registration",
			{"upi_transaction_no": self.upi_transaction_no, "name": ["!=", self.name or ""]},
		):
			frappe.throw(_("This UPI transaction number was already used."))

	def set_status(self):
		checks = (self.fee_status, self.affidavit_status)
		if "Correction" in checks:
			if not (self.correction_note or "").strip():
				frappe.throw(_("Write what the unit must correct."))
			self.status = "Correction"
		elif checks == ("Accepted", "Accepted"):
			self.status = "Approved"
			self.team_code = self.team_code or self.new_team_code()
		elif self.upi_transaction_no and self.payment_proof and self.affidavit:
			self.status = "Checking"
		else:
			self.status = "Interest"

	def new_team_code(self):
		while True:
			code = "YT-" + frappe.generate_hash(length=6).upper()
			if not frappe.db.exists("Yuva Unit Registration", {"team_code": code}):
				return code

	def on_update(self):
		if self.status == "Approved":
			self.make_teams()
		before = self.get_doc_before_save()
		if not before or before.status == self.status:
			return
		if self.status == "Checking":
			mail.to_committee(
				_("{0} is ready to check").format(self.unit),
				[_("{0} sent the fee proof and the affidavit.").format(self.unit)],
			)
		elif self.status == "Approved":
			mail.to_unit(
				self.unit,
				_("Your unit is approved"),
				[
					_("The committee accepted your fee and affidavit."),
					_("Your team code is {0}.").format(self.team_code),
					_(
						"Each team now has its own registration link and QR code. We also emailed the link to the team managers."
					),
				],
				_("Open the links and QR codes"),
			)
			for name in frappe.get_all("Yuva Team", {"registration": self.name}, pluck="name"):
				frappe.get_doc("Yuva Team", name).send_link()
		elif self.status == "Correction":
			mail.to_unit(
				self.unit,
				_("One thing to correct"),
				[_("The committee checked your papers and asks you to correct this:"), self.correction_note],
				_("Correct it"),
			)

	def make_teams(self):
		for letter, row in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", self.teams, strict=False):
			if not frappe.db.exists("Yuva Team", {"registration": self.name, "team_letter": letter}):
				frappe.get_doc(
					doctype="Yuva Team",
					registration=self.name,
					season=self.season,
					unit=self.unit,
					team_letter=letter,
					team_name=row.club_name,
					manager_name=row.manager_name,
					manager_email=row.manager_email,
					manager_mobile=row.manager_mobile,
				).insert(ignore_permissions=True)
