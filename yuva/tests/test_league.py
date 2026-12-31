import io
import re
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today
from frappe.utils.password import check_password
from frappe.website.path_resolver import resolve_redirect
from frappe.website.utils import get_role_home_page_via_hooks
from PIL import Image
from pypdf import PdfWriter
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from yuva.api import auth, committee, public, scorer, team, unit
from yuva.league import access, files, fixtures, mail, public_cache
from yuva.patches.v1 import season_two_look


def jpg(n):
	out = io.BytesIO()
	Image.new("RGB", (8, 8), (n % 256, n // 256 % 256, 90)).save(out, "JPEG", quality=100)
	return out.getvalue()


def pdf(n):
	out, writer = io.BytesIO(), PdfWriter()
	writer.add_blank_page(100 + n % 9000, 100)
	writer.write(out)
	return out.getvalue()


class TestLeague(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for dt in (
			"Yuva Match Event",
			"Yuva Match",
			"Yuva Scorer Match",
			"Yuva Scorer",
			"Yuva Player",
			"Yuva Team",
			"Yuva Registration Team",
			"Yuva Unit Registration",
			"Yuva Unit",
			"Yuva Season",
		):
			frappe.db.delete(dt)
		frappe.clear_cache(doctype="Yuva Season")
		frappe.cache.delete_keys("yuva")
		# Units start without a password, as on a new site.
		frappe.db.delete("__Auth", {"doctype": "User", "name": ["like", "yuva-unit%"]})
		new = {"user_type": "Website User", "last_login": None, "last_active": None}
		frappe.db.set_value("User", {"name": ["like", "yuva-unit%"]}, new)
		self.season = frappe.get_doc(
			doctype="Yuva Season",
			season_number=2,
			competition_name="Champions League",
			is_active=1,
			players_per_team=3,
			half_minutes=20,
			fee_per_team=500,
			registration_closes=add_days(today(), 5),
		).insert()
		for n in range(1, 7):
			committee.save_unit(f"T Unit {n}")
		self.n = 0
		self.links = {}
		committee_user = "yuva-committee@example.com"
		if not frappe.db.exists("User", committee_user):
			frappe.get_doc(
				doctype="User",
				email=committee_user,
				first_name="C",
				send_welcome_email=0,
				roles=[{"role": access.COMMITTEE}],
			).insert()
		self.committee = committee_user

	def tearDown(self):
		frappe.set_user("Administrator")

	def as_user(self, user):
		frappe.set_user(user)

	def clubs(self, no, teams):
		return [
			dict(
				club_name=f"Club {no}{x}",
				manager_name=f"Manager {no}{x}",
				manager_email=f"yuva-manager{no}{x}@example.com".lower(),
				manager_mobile="9847011111",
			)
			for x in "ABC"[:teams]
		]

	def person(self, no):
		"""The contact person. This email becomes the login of the unit."""
		return {
			"contact_role": "Secretary",
			"contact_name": f"Secretary {no}",
			"contact_mobile": "9847044444",
			"contact_email": f"yuva-unit{no}@example.com",
		}

	def send(self, no, clubs, utr=None, person=None, cash=None, **parts):
		"""Call the open form the way the browser does, without a login. Returns the private link's key."""
		self.as_user("Guest")
		old = getattr(frappe.local, "request", None)
		data = {k: (io.BytesIO(v), f"{k}.{files.kind_of(v) or 'bin'}") for k, v in parts.items()}
		frappe.local.request = Request(EnvironBuilder(method="POST", data=data).get_environ())
		# The form is limited per address, so each call comes from its own.
		frappe.local.request_ip = frappe.generate_hash()
		person = self.person(no) | (person or {})
		mode = "Cash" if cash else "UPI"
		try:
			out = unit.send_interest(
				f"T Unit {no}", frappe.as_json(clubs), frappe.as_json(person), mode, utr, cash
			)
		finally:
			frappe.local.request = old
		self.links[f"yuva-unit{no}@example.com"] = out["token"]
		return out["token"]

	def register(self, no, teams=1):
		self.send(no, self.clubs(no, teams))
		return f"yuva-unit{no}@example.com"

	def papers(self, email, utr):
		self.as_user("Guest")
		unit.save_payment("UPI", utr, token=self.links[email])
		doc = access.my_registration(token=self.links[email])
		files.save(doc, "payment_proof", "pay.jpg", jpg(int(utr[-4:])))
		files.save(doc, "affidavit", "aff.pdf", pdf(int(utr[-4:])))
		doc.save(ignore_permissions=True)
		return doc.name

	def approve(self, no, teams=1):
		email = self.register(no, teams)
		name = self.papers(email, f"{no:012d}")
		self.as_user(self.committee)
		committee.verify(name, "Accepted", "Accepted")
		return email

	def tokens(self, email):
		self.as_user(email)
		return [t["link"].rsplit("/", 1)[1] for t in unit.mine()["teams"]]

	def fill(self, email):
		tokens = self.tokens(email)
		self.as_user("Guest")
		names = []
		for token in tokens:
			name = frappe.db.get_value("Yuva Team", {"link_token": token})
			for j in range(1, 4):
				self.n += 1
				team.save_member(token, j, self.player(is_captain=j == 1))
				p = frappe.get_doc("Yuva Player", {"team": name, "jersey_no": j})
				files.save(p, "photo", "p.jpg", jpg(self.n))
				p.save(ignore_permissions=True)
			self.assertEqual(team.submit(token)["status"], "Submitted")
			names.append(name)
		self.as_user(self.committee)
		for t in names:
			committee.review_team(t, "Confirmed")
		return names

	def player(self, **kw):
		return (
			dict(
				full_name=f"Player {self.n}",
				mobile=f"98470{self.n:05d}",
				position="Defender",
				jersey_size="M",
				consent=1,
			)
			| kw
		)

	def play(self, name, a, b, **pens):
		scorer.set_state(name, "1st half")
		m = scorer.match(name)
		for side, goals in (("a", a), ("b", b)):
			for _i in range(goals):
				scorer.add_event(name, side, "Goal", m.players[side][0].name)
		return scorer.set_state(name, "Full time", **pens)

	# registration

	def test_interest_rules(self):
		email = self.register(1, 2)
		key = self.links[email]
		self.assertEqual(unit.mine(key)["fee_total"], 1000)
		self.assertEqual(unit.show_interest(self.clubs(1, 1), token=key)["fee_total"], 500)
		for bad in (
			self.clubs(1, 3),
			[self.clubs(1, 1)[0] | {"manager_mobile": "12345"}],
			[self.clubs(1, 1)[0] | {"manager_email": ""}],
			[self.clubs(1, 1)[0], self.clubs(1, 1)[0]],
		):
			with self.assertRaises(frappe.ValidationError):
				unit.show_interest(bad, token=key)
		self.papers(email, "123456789012")
		with self.assertRaises(frappe.ValidationError):
			unit.show_interest(self.clubs(1, 2), token=key)
		with self.assertRaises(frappe.ValidationError):
			self.send(2, self.clubs(1, 1))

	def test_no_login_until_approved(self):
		"""Interest needs no login. The private link works until approval, then the login does."""
		self.as_user("Guest")
		self.assertIn({"name": "T Unit 1", "sent": False}, unit.form()["units"])
		email = self.register(1)
		key = self.links[email]
		self.assertIn({"name": "T Unit 1", "sent": True}, unit.form()["units"])
		self.assertNotIn("example.com", frappe.as_json(unit.form()))
		self.assertIsNone(frappe.db.get_value("Yuva Unit", "T Unit 1", "user"))
		for bad in (None, "x" * 40, key[:-1]):
			with self.assertRaises(frappe.PermissionError):
				unit.mine(bad)
		name = self.papers(email, "123456789012")
		self.assertNotIn("/private/", frappe.as_json(unit.mine(key)))
		self.as_user(self.committee)
		self.assertIsNone(committee.registrations()[0].email)
		committee.verify(name, "Accepted", "Accepted")
		self.assertEqual(frappe.db.get_value("Yuva Unit", "T Unit 1", "user"), email)
		self.assertIn(access.UNIT, frappe.get_roles(email))
		self.as_user("Guest")
		out = unit.mine(key)
		self.assertEqual((out["status"], out["login"]), ("Approved", email))
		self.assertNotIn("teams", out)
		with self.assertRaises(frappe.ValidationError):
			unit.show_interest(self.clubs(1, 1), token=key)
		with self.assertRaises(frappe.PermissionError):
			unit.mine()
		self.as_user(email)
		self.assertEqual(len(unit.mine()["teams"]), 1)

	def test_wrong_interest_can_be_removed(self):
		email = self.register(1)
		name = self.papers(email, "123456789012")
		with self.assertRaises(frappe.PermissionError):
			committee.remove_interest(name)
		with self.assertRaises(frappe.ValidationError):
			self.send(1, self.clubs(1, 1))
		self.as_user(self.committee)
		committee.remove_interest(name)
		self.assertFalse(frappe.db.exists("File", {"attached_to_name": name}))
		self.as_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			unit.mine(self.links[email])
		self.approve(1)
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			committee.remove_interest(name)

	def test_two_units_cannot_share_a_login(self):
		self.register(1)
		with self.assertRaises(frappe.ValidationError):
			self.send(2, self.clubs(2, 1), person={"contact_email": "yuva-unit1@example.com"})
		self.as_user(self.committee)
		committee.save_unit("T Unit 3", enabled=0, name="T Unit 3")
		with self.assertRaises(frappe.ValidationError):
			self.send(3, self.clubs(3, 1))

	def test_interest_with_papers_in_one_form(self):
		key = self.send(1, self.clubs(1, 2), "123456789012", payment_proof=jpg(1), affidavit=pdf(1))
		out = unit.mine(key)
		self.assertEqual((out["status"], out["fee_total"]), ("Checking", 1000))
		self.assertTrue(out["payment_proof"] is True and out["affidavit"] is True)
		# Names and managers can still be corrected, but not the number of teams.
		unit.show_interest([c | {"manager_name": "New"} for c in self.clubs(1, 2)], token=key)
		self.assertEqual(unit.mine(key)["status"], "Checking")
		with self.assertRaises(frappe.ValidationError):
			unit.show_interest(self.clubs(1, 1), token=key)

	def test_contact_person_is_needed(self):
		for bad in (
			{"contact_role": ""},
			{"contact_role": "Coach"},
			{"contact_email": ""},
			{"contact_mobile": "123"},
			{"contact_name": " "},
		):
			with self.assertRaises(frappe.ValidationError):
				self.send(1, self.clubs(1, 1), person=bad)
		key = self.send(1, self.clubs(1, 1), person={"contact_role": "President"})
		self.assertEqual(unit.mine(key)["person"]["contact_role"], "President")
		self.as_user(self.committee)
		self.assertEqual(committee.registrations()[0].contact_mobile, "9847044444")

	def test_public_teams(self):
		"""Teams show after approval, players after the committee has confirmed the team, and no private details."""
		self.register(2)
		email = self.approve(1)
		self.as_user("Guest")
		self.assertEqual(
			[(t["unit"], t["confirmed"], t["players"]) for t in public.teams()], [("T Unit 1", False, [])]
		)
		self.fill(email)
		self.as_user("Guest")
		public_cache.clear()
		row = public.teams()[0]
		self.assertTrue(row["confirmed"])
		self.assertEqual(set(row["players"][0]), {"no", "name", "position", "captain"})
		frappe.db.set_value("Yuva Season", self.season.name, "show_lineups", 0)
		public_cache.clear()
		self.assertEqual(public.teams()[0]["players"], [])
		frappe.db.set_value("Yuva Season", self.season.name, "show_teams", 0)
		with self.assertRaises(frappe.PermissionError):
			public.teams()

	def test_season_two_look(self):
		"""The poster's details fill what is empty, and never replace a date that the committee chose."""
		values = {
			"season_number": 2,
			"is_active": 1,
			"match_date": None,
			"ground": None,
			"logo": "/files/a.png",
		}
		frappe.db.set_value("Yuva Season", self.season.name, values)
		season_two_look.execute()
		doc = self.season.reload()
		self.assertEqual((str(doc.match_date), str(doc.last_match_date)), ("2027-01-30", "2027-01-31"))
		self.assertEqual((doc.ground, doc.logo, doc.main_color), ("Paingottayi", "/files/a.png", "#7b2d84"))
		frappe.db.set_value("Yuva Season", doc.name, {"match_date": "2027-02-14", "last_match_date": None})
		season_two_look.execute()
		doc = self.season.reload()
		self.assertEqual((str(doc.match_date), doc.last_match_date), ("2027-02-14", None))

	def test_cash_payment(self):
		"""Cash needs the name of the person who received it, and no transaction number or screenshot."""
		key = self.send(1, self.clubs(1, 1), cash="Ravi  K", affidavit=pdf(1))
		out = unit.mine(key)
		self.assertEqual((out["status"], out["cash_given_to"]), ("Checking", "Ravi K"))
		self.as_user(self.committee)
		row = committee.registrations()[0]
		self.assertEqual((row.payment_mode, row.cash_given_to), ("Cash", "Ravi K"))
		committee.verify(row.name, "Correction", "Accepted", "Ravi did not get it")
		self.as_user("Guest")
		with self.assertRaises(frappe.ValidationError):
			unit.save_payment("Cash", token=key)
		with self.assertRaises(frappe.ValidationError):
			unit.save_payment("Cheque", cash_given_to="Ravi K", token=key)
		# Changing to UPI needs the UPI details, and back to cash clears them.
		self.assertEqual(unit.save_payment("UPI", "123456789012", token=key)["status"], "Interest")
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			committee.verify(row.name, "Accepted", "Accepted")
		self.as_user("Guest")
		out = unit.save_payment("Cash", "123456789012", "Anwar P", token=key)
		self.assertEqual((out["status"], out["upi_transaction_no"]), ("Checking", None))
		self.as_user(self.committee)
		committee.verify(row.name, "Accepted", "Accepted")
		self.assertEqual(frappe.db.get_value("Yuva Unit Registration", row.name, "status"), "Approved")

	def test_system_manager_can_do_everything(self):
		boss = "yuva-boss@example.com"
		if not frappe.db.exists("User", boss):
			roles = [{"role": "System Manager"}]
			frappe.get_doc(
				doctype="User", email=boss, first_name="B", send_welcome_email=0, roles=roles
			).insert()
		email = self.approve(1)
		name = self.fill(email)[0]
		token = self.tokens(email)[0]
		self.as_user("Administrator")
		self.season.reload().update({"registration_closes": add_days(today(), -1)})
		self.season.save()
		# After the last date nobody else can register, or change a confirmed team.
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			team.save_member(token, 1, {"full_name": "Other Name", "consent": 1})
		self.as_user(boss)
		for call in (
			committee.registrations,
			committee.teams,
			committee.units,
			committee.people,
			scorer.matches,
		):
			call()
		self.assertTrue(auth.me()["committee"] and auth.me()["scorer"])
		self.assertEqual(unit.form()["registration"], "open")
		out = team.save_member(token, 1, {"full_name": "Other Name", "consent": 1})
		self.assertTrue(out["can_edit"])
		self.assertFalse(out["can_submit"])
		self.assertEqual(frappe.db.get_value("Yuva Team", name, "status"), "Confirmed")
		self.as_user("Guest")
		self.assertFalse(team.get(token)["can_edit"])
		self.assertEqual(unit.form()["registration"], "closed")

	def test_committee_mail_goes_to_system_managers_without_a_committee(self):
		with patch("yuva.league.mail.COMMITTEE", "Yuva Role Nobody Has"):
			self.assertNotIn("Administrator", mail.committee_emails())
		self.assertIn(self.committee, mail.committee_emails())

	def test_unit_with_a_login_from_before(self):
		"""Units that got a login before the open form keep it, also without a contact person."""
		email = self.register(1)
		name = self.papers(email, "123456789012")
		frappe.db.set_value(
			"Yuva Unit Registration", name, {**dict.fromkeys(self.person(1)), "link_token": None}
		)
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			frappe.db.savepoint("early")
			try:
				committee.verify(name, "Accepted", "Accepted")
			finally:
				frappe.db.rollback(save_point="early")
		old = frappe.get_doc("Yuva Unit", "T Unit 1")
		old.email = "yuva-old1@example.com"
		old.make_user()
		old.save(ignore_permissions=True)
		self.as_user("yuva-old1@example.com")
		self.assertTrue(unit.mine()["person_missing"])
		self.as_user(self.committee)
		committee.verify(name, "Accepted", "Accepted")
		self.as_user("yuva-old1@example.com")
		self.assertEqual(unit.mine()["status"], "Approved")

	def test_emails(self):
		"""The contact person gets the private link, then every team link and the login. A manager gets one link."""
		email = "yuva-unit1@example.com"
		clubs = self.clubs(1, 2)
		clubs[1].update(manager_name="", manager_email="", manager_mobile="")
		everyone = {email}
		sent = {}
		with patch(
			"frappe.sendmail", lambda **kw: sent.setdefault(kw["recipients"][0], []).append(kw["message"])
		):
			key = self.send(1, clubs)
			self.assertEqual(set(sent), everyone)
			for who in everyone:
				self.assertIn(f"/yuva-champions-league/register/{key}", sent[who][0])
				self.assertNotIn("/login", sent[who][0])
			name = self.papers(email, "123456789012")
			self.as_user(self.committee)
			sent.clear()
			committee.verify(name, "Accepted", "Correction", "Signature is missing")
			self.assertEqual(set(sent), everyone)
			self.assertIn(f"/yuva-champions-league/register/{key}", sent[email][0])
			sent.clear()
			committee.verify(name, "Accepted", "Accepted")
			one, two = self.tokens(email)
			self.assertEqual(set(sent), everyone | {"yuva-manager1a@example.com"})
			for who in everyone:
				self.assertEqual(len(sent[who]), 1)
				for part in (
					one,
					two,
					"/login?redirect-to=/yuva-champions-league/unit",
					email,
					"Username: ",
					"Password: ",
				):
					self.assertIn(part, sent[who][0].replace("&quot;", '"'))
			self.assertIn(one, sent["yuva-manager1a@example.com"][0])
			self.assertNotIn(two, sent["yuva-manager1a@example.com"][0])
			# The team without a manager gets its link through the contact person.
			sent.clear()
			second = unit.mine()["teams"][1]
			unit.email_link(second["name"])
			self.assertEqual(set(sent), everyone)
			# The first manager gets the link that is already in use.
			sent.clear()
			unit.set_manager(second["name"], "New", "yuva-new@example.com", "9847022222")
			self.assertEqual(self.tokens(email)[1], two)
			self.assertIn(two, sent["yuva-new@example.com"][0])

	def test_team_without_manager_goes_all_the_way(self):
		email = "yuva-unit1@example.com"
		self.send(1, [self.clubs(1, 1)[0] | {"manager_name": "", "manager_email": "", "manager_mobile": ""}])
		name = self.papers(email, "123456789012")
		self.as_user(self.committee)
		committee.verify(name, "Accepted", "Accepted")
		team_name = self.fill(email)[0]
		self.assertEqual(frappe.db.get_value("Yuva Team", team_name, "status"), "Confirmed")
		committee.review_team(team_name, "Correction", "One photo is not clear")
		self.assertEqual(frappe.db.get_value("Yuva Team", team_name, "status"), "Correction")

	def test_interest_without_papers_waits(self):
		out = unit.mine(self.send(1, self.clubs(1, 1), "123456789012"))
		self.assertEqual((out["status"], out["upi_transaction_no"]), ("Interest", "123456789012"))
		for bad in (dict(utr="12"), dict(utr="123456789012"), dict(affidavit=b"broken")):
			with self.assertRaises(frappe.ValidationError):
				frappe.db.savepoint("form")
				try:
					self.send(2, self.clubs(2, 1), **bad)
				finally:
					frappe.db.rollback(save_point="form")
		self.assertFalse(frappe.db.exists("Yuva Unit Registration", {"unit": "T Unit 2"}))

	def test_unit_master(self):
		self.approve(1)
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			committee.save_unit("T Unit 9", "S", "yuva-unit1@example.com", "9847000099")
		committee.save_unit("T Unit 1", "New", "yuva-new1@example.com", "9847000001", name="T Unit 1")
		self.as_user("yuva-unit1@example.com")
		with self.assertRaises(frappe.PermissionError):
			unit.mine()
		self.as_user("yuva-new1@example.com")
		self.assertEqual(unit.mine()["unit"], "T Unit 1")
		self.as_user(self.committee)
		committee.save_unit(
			"T Unit 1", "New", "yuva-new1@example.com", "9847000001", name="T Unit 1", enabled=0
		)
		self.as_user("yuva-new1@example.com")
		with self.assertRaises(frappe.PermissionError):
			unit.mine()

	def test_closed_registration(self):
		self.season.reload().update({"registration_closes": add_days(today(), -1)})
		self.season.save()
		with self.assertRaises(frappe.ValidationError):
			self.register(1)

	def test_correction_then_approval(self):
		email = self.register(1, 2)
		name = self.papers(email, "123456789012")
		self.assertEqual(frappe.db.get_value("Yuva Unit Registration", name, "status"), "Checking")
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			committee.verify(name, "Accepted", "Correction")
		committee.verify(name, "Accepted", "Correction", "Signature is missing")
		self.as_user("Guest")
		self.assertEqual(unit.mine(self.links[email])["status"], "Correction")
		with self.assertRaises(frappe.ValidationError):
			unit.save_payment("UPI", "999999999999", token=self.links[email])
		self.as_user(self.committee)
		committee.verify(name, "Accepted", "Accepted")
		self.as_user(email)
		mine = unit.mine()
		self.assertEqual([t["club_name"] for t in mine["teams"]], ["Club 1A", "Club 1B"])
		self.assertTrue(mine["team_code"])

	def test_transaction_number_used_once(self):
		self.papers(self.register(1), "123456789012")
		with self.assertRaises(frappe.ValidationError):
			self.papers(self.register(2), "123456789012")

	def test_unit_cannot_touch_others(self):
		one, two = self.approve(1), self.approve(2)
		self.as_user(one)
		theirs = unit.mine()["teams"][0]["name"]
		self.as_user(two)
		for call in (
			lambda: unit.new_link(theirs),
			lambda: unit.email_link(theirs),
			lambda: unit.set_manager(theirs, "X", "x@example.com", "9847000000"),
			committee.registrations,
			committee.teams,
			committee.units,
			committee.random_draw,
			lambda: committee.verify("x", "Accepted", "Accepted"),
			scorer.matches,
		):
			with self.assertRaises(frappe.PermissionError):
				call()
		for dt in ("Yuva Player", "Yuva Unit Registration", "Yuva Team", "Yuva Unit"):
			self.assertFalse(frappe.has_permission(dt, "read"))

	def test_link_opens_only_its_own_team(self):
		one, two = self.tokens(self.approve(1, 2))
		self.assertEqual(len(one), 40)
		self.as_user("Guest")
		self.n = 1
		team.save_member(one, 1, self.player())
		self.assertEqual(len(team.get(one)["members"]), 1)
		self.assertEqual(team.get(two)["members"], [])
		for bad in ("", "x" * 40, one[:-1], "%" * 40):
			with self.assertRaises(frappe.PermissionError):
				team.get(bad)
		with self.assertRaises(frappe.ValidationError):
			team.remove_member(two, 1)

	def test_link_gives_back_no_private_details(self):
		token = self.tokens(self.approve(1))[0]
		self.as_user("Guest")
		self.n = 7
		out = frappe.as_json(team.save_member(token, 1, self.player()))
		for secret in ("9847000007", "/private/", "yuva-manager", token):
			self.assertNotIn(secret, out)
		# An empty field keeps what is saved.
		team.save_member(token, 1, {"full_name": "New Name", "consent": 1})
		saved = frappe.get_doc("Yuva Player", {"full_name": "New Name"})
		self.assertEqual((saved.mobile, saved.jersey_size), ("9847000007", "M"))

	def test_position_size_and_captain(self):
		email = self.approve(1)
		token = self.tokens(email)[0]
		name = frappe.db.get_value("Yuva Team", {"link_token": token})
		self.as_user("Guest")
		with self.assertRaises(frappe.ValidationError):
			team.save_member(token, 1, self.player(position="Coach"))
		with self.assertRaises(frappe.ValidationError):
			team.save_member(token, 1, self.player(jersey_size="Huge"))
		for j in range(1, 4):
			self.n += 1
			# Only the name, number, size and the tick about the original ID are needed.
			only = {"full_name": f"Only {j}", "jersey_size": None if j == 3 else "M", "consent": 1}
			out = team.save_member(token, j, only)
		self.assertEqual([m["missing"] for m in out["members"]], [[], [], ["jersey_size"]])
		self.assertEqual(out["members"][0]["mobile_end"], "")
		with self.assertRaisesRegex(frappe.ValidationError, "2 are ready"):
			team.submit(token)
		team.save_member(token, 3, {"jersey_size": "L"})
		with self.assertRaisesRegex(frappe.ValidationError, "2 are ready"):
			team.submit(token)
		team.save_member(token, 3, {"consent": 1})
		with self.assertRaisesRegex(frappe.ValidationError, "captain"):
			team.submit(token)
		# A new captain replaces the old one, and saving without the tick box changes nothing.
		team.save_member(token, 1, {"is_captain": 1, "consent": 1})
		out = team.save_member(token, 2, {"is_captain": 1, "consent": 1})
		self.assertEqual([m["is_captain"] for m in out["members"]], [False, True, False])
		out = team.save_member(token, 2, {"consent": 1})
		self.assertTrue(out["members"][1]["is_captain"])
		self.assertEqual(team.submit(token)["status"], "Submitted")
		# A team submitted before these details existed can still be confirmed.
		frappe.db.set_value("Yuva Player", {"team": name}, {"jersey_size": None, "is_captain": 0})
		self.as_user(self.committee)
		committee.review_team(name, "Confirmed")

	def test_new_link_stops_the_old_one(self):
		email = self.approve(1)
		old = self.tokens(email)[0]
		unit.new_link(unit.mine()["teams"][0]["name"])
		middle = self.tokens(email)[0]
		unit.set_manager(unit.mine()["teams"][0]["name"], "Other", "yuva-other@example.com", "9847022222")
		new = self.tokens(email)[0]
		self.as_user("Guest")
		for dead in (old, middle):
			with self.assertRaises(frappe.PermissionError):
				team.get(dead)
		self.assertEqual(team.get(new)["manager_name"], "Other")

	def test_no_link_before_approval_and_no_change_after_submit(self):
		email = self.register(1)
		self.assertEqual(unit.mine(self.links[email])["teams"], [])
		self.papers(email, "123456789012")
		self.as_user(self.committee)
		committee.verify("REG-Season 2-T Unit 1", "Accepted", "Accepted")
		token = self.tokens(email)[0]
		self.fill(email)
		self.as_user("Guest")
		self.assertEqual(team.get(token)["status"], "Confirmed")
		for call in (
			lambda: team.save_member(token, 1, self.player()),
			lambda: team.remove_member(token, 1),
			lambda: team.submit(token),
		):
			with self.assertRaises(frappe.ValidationError):
				call()

	def test_files_added_with_the_link_are_private(self):
		self.fill(self.approve(1))
		f = frappe.get_doc(
			"File", {"attached_to_doctype": "Yuva Player", "attached_to_field": "photo", "owner": "Guest"}
		)
		self.assertTrue(f.is_private)
		self.assertFalse(f.has_permission("read", user="Guest"))
		self.assertFalse(f.has_permission("read", user="yuva-unit1@example.com"))
		self.assertTrue(f.has_permission("read", user=self.committee))

	def test_every_committee_call_is_protected(self):
		self.as_user(self.approve(1))
		calls = [f for f in vars(committee).values() if callable(f) and f in frappe.whitelisted]
		self.assertGreater(len(calls), 18)
		for f in calls:
			inner = frappe.get_attr(f"{f.__module__}.{f.__name__}")
			import inspect

			source = inspect.getsource(inspect.unwrap(inner))
			self.assertIn("access.require_committee()", source, f.__name__)

	def test_private_files(self):
		one, two = self.approve(1), self.approve(2)
		name = frappe.db.get_value("Yuva Unit Registration", {"unit": "T Unit 1"})
		f = frappe.get_doc("File", {"attached_to_name": name, "attached_to_field": "affidavit"})
		self.assertTrue(f.is_private)
		self.assertTrue(f.has_permission("read", user=self.committee))
		for user in (one, two):
			self.assertFalse(f.has_permission("read", user=user))
		self.assertFalse(f.has_permission("read", user="Guest"))

	def test_file_checks(self):
		for field, content in (
			("photo", pdf(1)),
			("affidavit", b"%PDF-1.4 broken"),
			("payment_proof", jpg(1) + b"0" * 3 * files.MB),
			("affidavit", b"MZ virus"),
			("affidavit", b""),
			("photo", b"\xff\xd8\xffbroken"),
		):
			with self.assertRaises(frappe.ValidationError):
				files.check(field, content)
		self.assertEqual(files.check("affidavit", pdf(1)), "pdf")

	def test_photo_and_logo_of_any_size(self):
		def picture(mode, side, kind):
			out = io.BytesIO()
			Image.effect_noise((side, side), 90).convert(mode).save(out, kind)
			return out.getvalue()

		self.fill(self.approve(1))
		self.as_user("Guest")
		member = frappe.get_last_doc("Yuva Player")
		big = picture("RGB", 3500, "PNG")
		self.assertGreater(len(big), 8 * files.MB)
		for content in (big, picture("RGB", 20, "JPEG"), picture("RGBA", 900, "WEBP")):
			files.save(member, "photo", "x.heic", content)
			saved = frappe.get_doc("File", {"file_url": member.photo, "attached_to_name": member.name})
			image = Image.open(io.BytesIO(saved.get_content()))
			self.assertEqual((image.format, saved.is_private), ("JPEG", 1))
			self.assertLessEqual(max(image.size), 1600)
		club = frappe.get_last_doc("Yuva Team")
		clear = io.BytesIO()
		Image.new("RGBA", (2000, 1000), (0, 0, 0, 0)).save(clear, "PNG")
		files.save(club, "club_logo", "logo.png", clear.getvalue(), private=False)
		saved = frappe.get_doc("File", {"file_url": club.club_logo, "attached_to_name": club.name})
		image = Image.open(io.BytesIO(saved.get_content()))
		self.assertEqual((image.size, image.getpixel((0, 0))[3], saved.is_private), ((512, 256), 0, 0))
		with self.assertRaises(frappe.ValidationError):
			files.save(club, "club_logo", "logo.svg", b"<svg onload='alert(1)'/>", private=False)

	def test_season_logo_is_trimmed(self):
		"""A logo in the middle of a white page is cut to the logo."""
		page = Image.new("RGB", (3000, 4000), "white")
		page.paste("#eb3753", (500, 1000, 2500, 2000))
		out = io.BytesIO()
		page.save(out, "JPEG", quality=95)
		season = self.season.reload()
		files.save(season, "logo", "page.jpg", out.getvalue(), private=False)
		saved = frappe.get_doc("File", {"file_url": season.logo, "attached_to_name": season.name})
		width, height = Image.open(io.BytesIO(saved.get_content())).size
		self.assertAlmostEqual(width / height, 2, delta=0.05)
		self.assertEqual(width, 1600)

	def test_jersey_number(self):
		email = self.approve(1)
		token = self.tokens(email)[0]
		name = frappe.db.get_value("Yuva Team", {"link_token": token})
		self.as_user("Guest")
		self.n = 1
		with self.assertRaisesRegex(frappe.ValidationError, "1 to 99"):
			team.save_member(token, 0, self.player())
		with self.assertRaisesRegex(frappe.ValidationError, "1 to 99"):
			team.save_member(token, 0, self.player(jersey_no="100"))
		out = team.save_member(token, 0, self.player(jersey_no="77"))
		self.assertEqual([m["no"] for m in out["members"]], [77])
		player = frappe.db.get_value("Yuva Player", {"team": name})
		self.n = 2
		with self.assertRaisesRegex(frappe.ValidationError, "77 is already taken"):
			team.save_member(token, 0, self.player(jersey_no="77"))
		out = team.save_member(token, 0, self.player(jersey_no="7"))
		self.assertEqual([m["no"] for m in out["members"]], [7, 77])
		# A new number stays with the same member.
		out = team.save_member(token, 77, {"jersey_no": "10", "consent": 1})
		self.assertEqual([m["no"] for m in out["members"]], [7, 10])
		self.assertEqual(frappe.db.get_value("Yuva Player", player, "jersey_no"), 10)
		with self.assertRaisesRegex(frappe.ValidationError, "7 is already taken"):
			team.save_member(token, 10, {"jersey_no": "7", "consent": 1})
		self.as_user(email)
		members = unit.mine()["teams"][0]["members"]
		self.assertEqual([(m["no"], m["ready"]) for m in members], [(7, True), (10, True)])
		# A removed member frees the number.
		self.as_user("Guest")
		team.remove_member(token, 7)
		out = team.save_member(token, 0, self.player(jersey_no="7"))
		self.assertEqual([m["no"] for m in out["members"]], [7, 10])

	def test_member_rules(self):
		a, b = self.tokens(self.approve(1, 2))
		self.as_user("Guest")
		self.n = 1
		team.save_member(a, 1, self.player())
		for bad in (
			self.player(),
			self.player(full_name="player  1."),
			self.player(full_name="Other", mobile="12345"),
			self.player(full_name=""),
		):
			with self.assertRaises(frappe.ValidationError):
				team.save_member(b, 1, bad)
		# The same name in one team needs two mobile numbers, or an initial.
		with self.assertRaisesRegex(frappe.ValidationError, "already in this team"):
			team.save_member(a, 2, self.player(mobile=None))
		team.save_member(a, 2, self.player(full_name="P2"))
		# In another team it may be another person, so the committee sees it and decides.
		team.save_member(b, 1, self.player(mobile=None))
		self.as_user(self.committee)
		first, second = committee.teams()["teams"]
		self.assertEqual([p.same_name for p in first.players], [[second.team_name], []])
		self.assertEqual(second.players[0].same_name, [first.team_name])
		self.as_user("Guest")
		with self.assertRaises(frappe.ValidationError):
			team.submit(a)
		# A team of three can use the number 4, but cannot have a fourth member.
		team.save_member(a, 4, self.player(full_name="P4"))
		with self.assertRaisesRegex(frappe.ValidationError, "already has 3"):
			team.save_member(a, 5, self.player(full_name="P5"))

	# competition

	def full_season(self):
		for n in range(1, 5):
			self.fill(self.approve(n, 2 if n < 4 else 1))
		self.as_user(self.committee)
		committee.random_draw()
		return committee.confirm_draw()

	def test_groups_to_final(self):
		out = self.full_season()
		self.assertEqual(public.season()["registration"], "closed")
		group = [m for m in out["matches"] if m.stage == "Group"]
		self.assertEqual(len(group), 9)
		self.assertEqual(len(out["matches"]), 12)
		by_group = {}
		for t in out["teams"]:
			by_group.setdefault(t.group_name, []).append(t.unit)
		for units in by_group.values():
			self.assertEqual(len(units), len(set(units)))
		rank = {t.name: i for i, t in enumerate(out["teams"])}
		for m in group:
			self.play(m.name, *((2, 0) if rank[m.team_a] < rank[m.team_b] else (0, 2)))
		semi = [m for m in committee.draw()["matches"] if m.stage == "Semi-final"]
		self.assertTrue(all(m.team_a and m.team_b for m in semi))
		self.assertIsNone(public.table()["knockout"][-1].team_a)

		with self.assertRaises(frappe.ValidationError):
			self.play(semi[0].name, 1, 1)
		done = scorer.set_state(semi[0].name, "Full time", penalties_a=3, penalties_b=4)
		self.assertEqual(done.winner, done.team_b)
		self.play(semi[1].name, 1, 0)
		final = committee.draw()["matches"][-1]
		self.assertEqual({final.team_a, final.team_b}, {done.team_b, semi[1].team_a})

		# Swapping first and second place would change semi-finals that are already played.
		through = {m[k] for m in semi for k in ("team_a", "team_b")}
		game = next(m for m in group if {m.team_a, m.team_b} <= through)
		first = min((game.team_a, game.team_b), key=rank.get)
		other = "b" if first == game.team_a else "a"
		scorer.add_event(game.name, other, "Own Goal")
		with self.assertRaises(frappe.ValidationError):
			scorer.add_event(game.name, other, "Own Goal")

	def test_lots_when_level(self):
		self.full_season()
		for m in committee.draw()["matches"]:
			if m.stage == "Group":
				self.play(m.name, 0, 0)
		out = committee.draw()
		self.assertEqual(len(out["undecided"]), 2)
		self.assertIsNone(out["matches"][9].team_a)
		for u in out["undecided"]:
			out = committee.set_lots([t["name"] for t in reversed(u["teams"])])
		self.assertFalse(out["undecided"])
		self.assertTrue(out["matches"][9].team_a)

	def test_reopen_only_before_first_match(self):
		out = self.full_season()
		committee.reopen_draw()
		self.assertFalse(frappe.db.count("Yuva Match"))
		out = committee.confirm_draw()
		scorer.set_state(out["matches"][0].name, "1st half")
		with self.assertRaises(frappe.ValidationError):
			committee.reopen_draw()

	def test_league_and_knockout_formats(self):
		for n in range(1, 4):
			self.fill(self.approve(n, 2 if n == 1 else 1))
		self.as_user(self.committee)
		season = frappe.get_doc("Yuva Season", self.season.name)
		season.update({"format": "League"})
		season.save()
		out = committee.confirm_draw()
		self.assertEqual({m.stage for m in out["matches"]}, {"League"})
		self.assertEqual(len(out["matches"]), 6)
		self.assertEqual(len(public.table()["groups"][0]["rows"]), 4)
		committee.reopen_draw()
		season.reload().update({"format": "Knockout"})
		season.save()
		out = committee.confirm_draw()
		self.assertEqual([m.stage for m in out["matches"]], ["Semi-final", "Semi-final", "Final"])
		first = out["matches"][0]
		self.assertTrue(first.team_a and first.team_b)
		unit_of = {t.name: t.unit for t in out["teams"]}
		for m in out["matches"][:2]:
			self.assertNotEqual(unit_of[m.team_a], unit_of[m.team_b])

	def test_scorer_scope(self):
		out = self.full_season()
		one, two = out["matches"][0].name, out["matches"][1].name
		email = "yuva-scorer@example.com"
		row = committee.add_scorer("Scorer", email)["scorers"][0]
		committee.save_scorer(row["name"], "Chosen matches", matches=[one])
		self.as_user(email)
		self.assertEqual([m.name for m in scorer.matches()], [one])
		scorer.set_state(one, "1st half")
		with self.assertRaises(frappe.PermissionError):
			scorer.set_state(two, "1st half")
		m = scorer.match(one)
		with self.assertRaises(frappe.ValidationError):
			scorer.add_event(one, "a", "Goal", m.players["b"][0].name)
		scorer.add_event(one, "a", "Goal", m.players["a"][0].name)
		scorer.add_event(one, "a", "Own Goal")
		self.assertEqual(scorer.undo(one).score_a, 1)
		scorer.set_state(one, "Full time")
		with self.assertRaises(frappe.PermissionError):
			scorer.undo(one)
		with self.assertRaises(frappe.PermissionError):
			committee.people()

	def test_clock(self):
		name = self.full_season()["matches"][0].name
		self.assertEqual(scorer.set_state(name, "1st half").minute, 0)
		self.assertEqual(scorer.move_clock(name, 1).minute, 1)
		scorer.set_state(name, "Half time")
		self.assertEqual(scorer.set_state(name, "2nd half").minute, 20)

	def test_public_shows_no_private_details(self):
		name = self.full_season()["matches"][0].name
		scorer.set_state(name, "1st half")
		m = scorer.match(name)
		scorer.add_event(name, "a", "Goal", m.players["a"][0].name)
		self.as_user("Guest")
		text = frappe.as_json([public.season(), public.live(), public.match(name), public.table()])
		for secret in (
			"9847",
			"example.com",
			"/private/",
			"upi",
			"photo",
		):
			self.assertNotIn(secret, text)
		self.assertIn("Player ", text)

	def test_hidden_parts_stay_hidden(self):
		name = self.full_season()["matches"][0].name
		season = frappe.get_doc("Yuva Season", self.season.name)
		season.update({"show_lineups": 0, "show_table": 0})
		season.save()
		self.as_user("Guest")
		self.assertNotIn("lineups", public.match(name))
		with self.assertRaises(frappe.PermissionError):
			public.table()

	def test_delete_old_ids(self):
		"""Members saved with the first form have a date of birth and an ID proof, which are not needed now."""
		name = self.fill(self.approve(1))[0]
		p = frappe.get_doc("Yuva Player", {"team": name, "jersey_no": 1})
		old = {"date_of_birth": "2000-01-01", "id_type": "Voter ID", "id_number": "ABC1234567"}
		p.db_set(old | {"id_proof": "/private/files/id.pdf"})
		f = dict(attached_to_doctype="Yuva Player", attached_to_name=p.name, attached_to_field="id_proof")
		file = frappe.get_doc(doctype="File", file_name="id.pdf", is_private=1, content=pdf(1), **f).insert()
		p.db_set("id_proof", file.file_url)
		self.as_user(self.committee)
		self.assertEqual(committee.teams()["old_ids"], 1)
		self.assertNotIn("ABC1234567", frappe.as_json(committee.teams()))
		out = committee.delete_old_ids()
		self.assertEqual((out["old_ids"], len(out["teams"][0].players)), (0, 3))
		self.assertFalse(frappe.db.exists("File", file.name))
		p.reload()
		self.assertFalse(any(p.get(k) for k in (*old, "id_proof")))
		self.assertTrue(p.photo)

	def test_new_season_keeps_settings(self):
		self.as_user(self.committee)
		committee.new_season(3)
		self.assertEqual(access.active_season().name, "Season 3")
		self.assertEqual(access.active_season().players_per_team, 3)
		self.assertEqual(frappe.db.count("Yuva Season", {"is_active": 1}), 1)

	def test_old_addresses_still_work(self):
		"""Links, QR codes and emails with the first address open the same page at the new one."""
		for old in ("league", "league/team/abc", "league/register/abc", "league/committee/units"):
			with self.assertRaises(frappe.Redirect):
				resolve_redirect(old)
			self.assertEqual(
				frappe.flags.redirect_location, "/" + old.replace("league", "yuva-champions-league", 1)
			)
		resolve_redirect("yuva-champions-league/unit")

	def test_password_by_email(self):
		"""The approval email has a password that works. It is never changed for a person who uses it."""
		email = "yuva-unit1@example.com"
		sent = []

		def password():
			found = re.findall(r"Password: ([a-z0-9-]+)<", sent[-1]["message"])
			return found[0] if found else None

		with patch("frappe.sendmail", lambda **kw: sent.append(kw) if kw["recipients"] == [email] else None):
			self.approve(1)
			first = password()
			self.assertRegex(first, r"^[a-z2-9]{4}-[a-z2-9]{4}-[a-z2-9]{4}$")
			self.assertEqual(check_password(email, first), email)
			self.assertTrue(sent[-1]["redact_message_after_send"])
			self.assertNotIn(first, frappe.as_json(unit.form()))
			# A later email about the teams does not repeat or change it.
			frappe.get_doc("Yuva Unit Registration", {"contact_email": email}).send_approval()
			self.assertEqual(len(sent), 3)
			self.assertIsNone(password())
			# The unit never signed in, so the committee can send a new one.
			self.as_user(self.committee)
			committee.invite_unit("T Unit 1")
			second = password()
			self.assertNotEqual(first, second)
			self.assertEqual(check_password(email, second), email)
			# After signing in, the password belongs to the unit.
			frappe.db.set_value("User", email, "last_login", frappe.utils.now())
			committee.invite_unit("T Unit 1")
			self.assertIsNone(password())
			self.assertIn("Forgot password?", sent[-1]["message"].replace("&quot;", '"'))
			self.assertEqual(check_password(email, second), email)
		# The password of a desk user is never touched.
		frappe.db.set_value("User", email, {"user_type": "System User", "last_login": None})
		self.assertIsNone(access.new_password(email, again=True))

	def test_emails_open_the_login_page(self):
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			committee.invite_unit("T Unit 1")
		self.approve(1)
		self.as_user(self.committee)
		committee.invite_unit("T Unit 1")
		self.assertTrue(mail.login_url("/unit").endswith("/login?redirect-to=/yuva-champions-league/unit"))
		self.as_user("yuva-unit1@example.com")
		self.assertTrue(auth.me()["unit"])
		self.assertEqual(get_role_home_page_via_hooks(), "yuva-champions-league/start")
		self.as_user("Guest")
		self.assertIsNone(auth.me()["user"])
