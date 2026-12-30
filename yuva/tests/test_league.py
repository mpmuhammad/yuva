import io

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today
from PIL import Image
from pypdf import PdfWriter

from yuva.api import auth, branch, committee, public, scorer
from yuva.league import access, files, fixtures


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
			"Yuva Branch Registration",
			"Yuva Season",
		):
			frappe.db.delete(dt)
		frappe.clear_cache(doctype="Yuva Season")
		frappe.cache.delete_keys("yuva")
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
			committee.add_named("Yuva Branch", "branch_name", f"T Branch {n}")
		self.n = 0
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

	def register(self, no, teams=1):
		self.as_user("Guest")
		email = f"yuva-branch{no}@example.com"
		branch.register(f"T Branch {no}", f"Secretary {no}", f"98470000{no:02d}", email, teams)
		return email

	def papers(self, email, utr):
		self.as_user(email)
		branch.save_payment(utr)
		doc = access.my_registration()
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

	def fill(self, email):
		self.as_user(email)
		names = []
		for t in branch.mine()["teams"]:
			for j in range(1, 4):
				self.n += 1
				out = branch.save_player(t["name"], j, self.player())
				p = frappe.get_doc("Yuva Player", out["players"][j - 1]["name"])
				files.save(p, "photo", "p.jpg", jpg(self.n))
				files.save(p, "id_proof", "i.pdf", pdf(self.n))
				p.save(ignore_permissions=True)
			branch.submit_team(t["name"])
			names.append(t["name"])
		self.as_user(self.committee)
		for t in names:
			committee.review_team(t, "Confirmed")
		return names

	def player(self, **kw):
		return (
			dict(
				full_name=f"Player {self.n}",
				date_of_birth=str(add_days("2000-01-01", self.n)),
				mobile="9847012345",
				id_type="Voter ID",
				id_number=f"ABC{self.n:07d}",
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

	def test_registration_rules(self):
		self.register(1, 2)
		with self.assertRaises(frappe.ValidationError):
			self.register(1)
		with self.assertRaises(frappe.ValidationError):
			self.register(2, 3)
		self.as_user("Guest")
		with self.assertRaises(frappe.ValidationError):
			branch.register("T Branch 3", "S", "12345", "x3@example.com", 1)
		with self.assertRaises(frappe.PermissionError):
			branch.mine()

	def test_closed_registration(self):
		self.season.reload().update({"registration_closes": add_days(today(), -1)})
		self.season.save()
		with self.assertRaises(frappe.ValidationError):
			self.register(1)

	def test_correction_then_approval(self):
		email = self.register(1, 2)
		name = self.papers(email, "123456789012")
		self.assertEqual(frappe.db.get_value("Yuva Branch Registration", name, "status"), "Checking")
		self.as_user(self.committee)
		with self.assertRaises(frappe.ValidationError):
			committee.verify(name, "Accepted", "Correction")
		committee.verify(name, "Accepted", "Correction", "Signature is missing")
		self.as_user(email)
		self.assertEqual(branch.mine()["status"], "Correction")
		with self.assertRaises(frappe.ValidationError):
			branch.save_payment("999999999999")
		self.as_user(self.committee)
		committee.verify(name, "Accepted", "Accepted")
		self.as_user(email)
		mine = branch.mine()
		self.assertEqual([t["letter"] for t in mine["teams"]], ["A", "B"])
		self.assertTrue(mine["team_code"])

	def test_transaction_number_used_once(self):
		self.papers(self.register(1), "123456789012")
		with self.assertRaises(frappe.ValidationError):
			self.papers(self.register(2), "123456789012")

	def test_branch_cannot_touch_others(self):
		one, two = self.approve(1), self.approve(2)
		self.as_user(one)
		theirs = branch.mine()["teams"][0]["name"]
		self.n = 1
		out = branch.save_player(theirs, 1, self.player())
		player = out["players"][0]["name"]
		self.as_user(two)
		for call in (
			lambda: branch.save_player(theirs, 1, self.player()),
			lambda: branch.save_team_name(theirs, "X"),
			lambda: branch.remove_player(player),
			lambda: branch.submit_team(theirs),
			committee.registrations,
			committee.teams,
			committee.random_draw,
			lambda: committee.verify("x", "Accepted", "Accepted"),
			scorer.matches,
		):
			with self.assertRaises(frappe.PermissionError):
				call()
		for dt in ("Yuva Player", "Yuva Branch Registration", "Yuva Team"):
			self.assertFalse(frappe.has_permission(dt, "read"))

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
		name = frappe.db.get_value("Yuva Branch Registration", {"email": one})
		f = frappe.get_doc("File", {"attached_to_name": name, "attached_to_field": "affidavit"})
		self.assertTrue(f.is_private)
		self.assertTrue(f.has_permission("read", user=one))
		self.assertTrue(f.has_permission("read", user=self.committee))
		self.assertFalse(f.has_permission("read", user=two))
		self.assertFalse(f.has_permission("read", user="Guest"))

	def test_file_checks(self):
		for field, content in (
			("photo", pdf(1)),
			("id_proof", b"%PDF-1.4 broken"),
			("photo", jpg(1) + b"0" * files.MB),
			("affidavit", b"MZ virus"),
			("id_proof", b""),
			("photo", b"\xff\xd8\xffbroken"),
		):
			with self.assertRaises(frappe.ValidationError):
				files.check(field, content)
		self.assertEqual(files.check("id_proof", pdf(1)), "pdf")

	def test_player_rules(self):
		self.as_user(self.approve(1, 2))
		a, b = [t["name"] for t in branch.mine()["teams"]]
		self.n = 1
		branch.save_player(a, 1, self.player())
		for bad in (
			self.player(),
			self.player(id_number="XYZ1234567"),
			self.player(full_name="Other", date_of_birth="1999-01-01"),
			self.player(
				full_name="Q", date_of_birth="1998-01-01", id_type="Aadhaar", id_number="123456789012"
			),
		):
			with self.assertRaises(frappe.ValidationError):
				branch.save_player(b, 1, bad)
		branch.save_player(
			a, 2, self.player(full_name="P2", date_of_birth="1990-02-02", id_type="Aadhaar", id_number="1234")
		)
		branch.save_player(
			b, 1, self.player(full_name="P3", date_of_birth="1991-02-02", id_type="Aadhaar", id_number="1234")
		)
		with self.assertRaises(frappe.ValidationError):
			branch.submit_team(a)
		with self.assertRaises(frappe.ValidationError):
			branch.save_player(
				a, 4, self.player(full_name="P4", date_of_birth="1992-02-02", id_number="ABC9999999")
			)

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
			by_group.setdefault(t.group_name, []).append(t.branch)
		for branches in by_group.values():
			self.assertEqual(len(branches), len(set(branches)))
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
		branch_of = {t.name: t.branch for t in out["teams"]}
		for m in out["matches"][:2]:
			self.assertNotEqual(branch_of[m.team_a], branch_of[m.team_b])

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
			"ABC0",
			"example.com",
			"date_of_birth",
			"/private/",
			"id_number",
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

	def test_delete_id_files_after_the_end(self):
		self.full_season()
		with self.assertRaises(frappe.ValidationError):
			committee.delete_id_files()
		frappe.db.set_value("Yuva Match", {"season": self.season.name}, "state", "Full time")
		self.assertEqual(committee.delete_id_files()["deleted"], 21)
		self.assertFalse(
			frappe.db.count(
				"File",
				{
					"attached_to_doctype": "Yuva Player",
					"attached_to_field": "id_proof",
					"attached_to_name": ["in", frappe.get_all("Yuva Player", pluck="name")],
				},
			)
		)

	def test_new_season_keeps_settings(self):
		self.as_user(self.committee)
		committee.new_season(3)
		self.assertEqual(access.active_season().name, "Season 3")
		self.assertEqual(access.active_season().players_per_team, 3)
		self.assertEqual(frappe.db.count("Yuva Season", {"is_active": 1}), 1)

	def test_sign_in_link(self):
		email = self.register(1)
		self.assertEqual(auth.send_link("nobody@example.com"), auth.send_link(email))
