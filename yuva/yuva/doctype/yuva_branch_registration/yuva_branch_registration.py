# Copyright (c) 2026, zoul and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import validate_email_address

from yuva.league import access, mail


def check_mobile(value):
	value = re.sub(r"[\s-]", "", value or "")
	value = re.sub(r"^(\+91|0)(?=\d{10}$)", "", value)
	if not re.fullmatch(r"[6-9]\d{9}", value):
		frappe.throw(_("Enter a 10-digit mobile number."))
	return value


class YuvaBranchRegistration(Document):
	def before_insert(self):
		self.email = (self.email or "").strip().lower()
		self.user = access.ensure_user(self.email, self.secretary_name, access.BRANCH)

	def validate(self):
		season = frappe.get_cached_doc("Yuva Season", self.season)
		self.mobile = check_mobile(self.mobile)
		self.email = validate_email_address((self.email or "").strip().lower(), throw=True)
		if not 1 <= self.team_count <= season.max_teams_per_branch:
			frappe.throw(_("A branch can enter {0} teams at most.").format(season.max_teams_per_branch))
		if self.has_value_changed("team_count") and frappe.db.exists(
			"Yuva Team", {"registration": self.name}
		):
			frappe.throw(_("The teams are already open, so their number cannot change."))
		if frappe.db.exists(
			"Yuva Branch Registration",
			{"season": self.season, "email": self.email, "name": ["!=", self.name or ""]},
		):
			frappe.throw(_("This email is already used by another branch."))
		self.check_transaction()
		self.set_status()

	def check_transaction(self):
		if not self.upi_transaction_no:
			return
		self.upi_transaction_no = self.upi_transaction_no.strip()
		if not re.fullmatch(r"\d{12}", self.upi_transaction_no):
			frappe.throw(_("The UPI transaction number has 12 digits."))
		if frappe.db.exists(
			"Yuva Branch Registration",
			{"upi_transaction_no": self.upi_transaction_no, "name": ["!=", self.name or ""]},
		):
			frappe.throw(_("This UPI transaction number was already used."))

	def set_status(self):
		checks = (self.fee_status, self.affidavit_status)
		if "Correction" in checks:
			if not (self.correction_note or "").strip():
				frappe.throw(_("Write what the branch must correct."))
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
			if not frappe.db.exists("Yuva Branch Registration", {"team_code": code}):
				return code

	def on_update(self):
		if self.status == "Approved":
			self.make_teams()
		before = self.get_doc_before_save()
		if not before or before.status == self.status:
			return
		if self.status == "Checking":
			mail.to_committee(
				_("{0} is ready to check").format(self.branch),
				[_("{0} sent the fee proof and the affidavit.").format(self.branch)],
			)
		elif self.status == "Approved":
			mail.to_branch(
				self,
				_("Your branch is approved"),
				[
					_("The committee accepted your fee and affidavit."),
					_("Your team code is {0}.").format(self.team_code),
					_("Add your players now."),
				],
				_("Add players"),
			)
		elif self.status == "Correction":
			mail.to_branch(
				self,
				_("One thing to correct"),
				[_("The committee checked your papers and asks you to correct this:"), self.correction_note],
				_("Correct it"),
			)

	def make_teams(self):
		for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[: self.team_count]:
			if not frappe.db.exists("Yuva Team", {"registration": self.name, "team_letter": letter}):
				team_name = f"{self.branch} {letter}" if self.team_count > 1 else self.branch
				frappe.get_doc(
					doctype="Yuva Team",
					registration=self.name,
					season=self.season,
					branch=self.branch,
					team_letter=letter,
					team_name=team_name[:40],
				).insert(ignore_permissions=True)
