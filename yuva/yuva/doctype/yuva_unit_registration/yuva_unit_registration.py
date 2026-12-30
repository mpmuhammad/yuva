# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document

from yuva.league import checks, mail


class YuvaUnitRegistration(Document):
	def validate(self):
		checks.contact(self, "contact", _("contact person"))
		self.link_token = self.link_token or frappe.generate_hash(length=40)
		self.check_login_email()
		self.check_teams()
		self.check_payment()
		self.set_status()

	def link(self):
		return mail.page_url(f"/register/{self.link_token}")

	def check_login_email(self):
		"""The contact person's email becomes the login of the unit, so two units cannot share one."""
		if not self.contact_email:
			return
		unit = {"email": self.contact_email, "name": ["!=", self.unit]}
		other = {"contact_email": self.contact_email, "season": self.season, "unit": ["!=", self.unit]}
		if frappe.db.exists("Yuva Unit", unit) or frappe.db.exists("Yuva Unit Registration", other):
			frappe.throw(_("Another unit already uses the email {0}.").format(self.contact_email))

	def check_teams(self):
		limit = frappe.get_cached_value("Yuva Season", self.season, "max_teams_per_unit")
		if not 1 <= len(self.teams) <= limit:
			frappe.throw(_("A unit can enter {0} teams at most.").format(limit))
		names = []
		for row in self.teams:
			row.club_name = checks.words(row.club_name)
			if not row.club_name:
				frappe.throw(_("Enter the club name of every team."))
			checks.contact(row, "manager", _("manager of {0}").format(row.club_name))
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

	def check_payment(self):
		"""UPI has a transaction number and a screenshot. Cash has the name of the person who received it."""
		if self.payment_mode == "Cash":
			self.upi_transaction_no = None
			self.cash_given_to = checks.words(self.cash_given_to) or None
			return
		self.cash_given_to = None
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

	def is_paid(self):
		if self.payment_mode == "Cash":
			return bool(self.cash_given_to)
		return bool(self.upi_transaction_no and self.payment_proof)

	def set_status(self):
		checks = (self.fee_status, self.affidavit_status)
		if "Correction" in checks:
			if not (self.correction_note or "").strip():
				frappe.throw(_("Write what the unit must correct."))
			self.status = "Correction"
		elif checks == ("Accepted", "Accepted"):
			self.status = "Approved"
			self.team_code = self.team_code or self.new_team_code()
		elif self.is_paid() and self.affidavit:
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
			frappe.get_doc("Yuva Unit", self.unit).give_login(self)
			self.send_approval()
		elif self.status == "Correction":
			mail.to_contact(
				self,
				_("One thing to correct"),
				[_("The committee checked your papers and asks you to correct this:"), self.correction_note],
				[(_("Correct it"), self.link())],
			)

	def send_receipt(self):
		"""The first email, with the private link. No login is needed until the unit is approved."""
		mail.to_contact(
			self,
			_("{0}: we received your interest").format(self.unit),
			[
				_("We received the interest of {0} in the football league.").format(self.unit),
				None
				if self.status == "Checking"
				else _("The payment details or the affidavit are still missing. Add them soon."),
				_(
					"Use this link to see the status and to add or change details until the committee approves. No login is needed. Do not share the link."
				),
				_("After approval, we email you the links of the teams and the login of the unit."),
			],
			[(_("Open your registration"), self.link())],
		)

	def send_approval(self):
		"""The contact person gets every team's link. A manager gets the link of one team."""
		names = frappe.get_all("Yuva Team", {"registration": self.name}, order_by="team_letter", pluck="name")
		teams = [frappe.get_doc("Yuva Team", name) for name in names]
		mail.to_contact(
			self,
			_("Your unit is approved"),
			[
				_("The committee accepted the fee and affidavit of {0}.").format(self.unit),
				_("Your team code is {0}.").format(self.team_code),
				_(
					"Use the link of each team to add or change its members. Share it only with that team: anyone who has it can add members."
				),
				_("The unit page has the QR codes, and there you can add or change a team manager."),
			],
			[(_("Update {0}").format(team.team_name), team.link()) for team in teams],
		)
		for team in teams:
			if team.manager_email:
				team.send_link()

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
