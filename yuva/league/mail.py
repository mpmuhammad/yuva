import frappe
from frappe import _
from frappe.utils import escape_html, get_url

from yuva.league.access import COMMITTEE, new_password

HOME = "/yuva-champions-league"


def committee_emails():
	"""The match committee, or the System Managers while nobody has that role."""
	for role in (COMMITTEE, "System Manager"):
		users = frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent")
		filters = {"name": ["in", users], "enabled": 1, "email": ["is", "set"]}
		emails = [
			u.email
			for u in frappe.get_all("User", filters=filters, fields=["name", "email"])
			if u.name != "Administrator"
		]
		if emails:
			return emails
	return []


def send(recipients, subject, paragraphs, button=None, link=None, more=(), secret=False):
	"""Queue an email. A mail problem is logged and never blocks the registration or the match.

	`more` holds other (button, link) pairs, shown after the first one. A `secret` email has a password:
	Frappe removes its text from the Email Queue after sending.
	"""
	recipients = [r for r in ([recipients] if isinstance(recipients, str) else recipients) if r]
	if not recipients:
		return
	body = "".join(f"<p>{escape_html(p)}</p>" for p in paragraphs if p)
	for text, url in [(button, link), *more]:
		if not url:
			continue
		body += (
			f'<p><a href="{escape_html(url)}" style="display:inline-block;padding:12px 20px;'
			f'background:#7b2d84;color:#ffffff;border-radius:8px;text-decoration:none"><span style="color:#ffffff">{escape_html(text)}</span></a></p>'
		)
	options = {}
	# Older versions of Frappe 16 cannot remove the text.
	if secret and frappe.get_meta("Email Queue").has_field("redact_message_after_send"):
		options["redact_message_after_send"] = True
	try:
		frappe.sendmail(recipients=recipients, subject=subject, message=body, delayed=True, **options)
	except Exception:
		# The plain traceback, because the detailed one shows the text of the email.
		frappe.log_error(title="Yuva: email not sent", message=frappe.get_traceback())
		frappe.clear_last_message()


def page_url(path):
	"""The full address of a page of the app, such as `/register`."""
	return get_url(HOME + path)


def login_url(path):
	"""Frappe's own login page. After it, the person continues to this page of the app."""
	return get_url(f"/login?redirect-to={HOME}{path}")


def first_time(email):
	return _(
		'Sign in with {0}. The first time, choose "Forgot password?" on the login page to set your password.'
	).format(email)


def login_lines(unit, again=False):
	"""How the unit signs in: with the username and a new password, or with the password it already has."""
	password = new_password(unit.user, again)
	if not password:
		return False, [
			_(
				'Sign in with {0} and your password. If you do not have it, choose "Forgot password?" on the login page.'
			).format(unit.email)
		]
	return True, [
		_("Username: {0}").format(unit.email),
		_("Password: {0}").format(password),
		_(
			'You can keep this password, or change it after you sign in: choose "Change password" at the bottom of the page. Do not share it.'
		),
	]


def to_unit(unit, subject, paragraphs, button=None, secret=False):
	unit = frappe.get_cached_doc("Yuva Unit", unit)
	if not (unit.email and unit.user and unit.enabled):
		return
	send(
		unit.email,
		subject,
		[_("Hello {0},").format(unit.secretary_name or unit.name), *paragraphs],
		button or _("Open your unit page"),
		login_url("/unit"),
		secret=secret,
	)


def to_contact(registration, subject, paragraphs, buttons):
	"""Write to the contact person and the unit's own email, each address once.

	An approved unit has a login. The first email after approval has its username and password.
	"""
	unit = frappe.get_cached_doc("Yuva Unit", registration.unit)
	people = {}
	secret, sign_in = False, []
	if unit.email and unit.user and unit.enabled:
		people[unit.email] = unit.secretary_name or unit.name
		if registration.status == "Approved":
			buttons = [*buttons, (_("Open your unit page"), login_url("/unit"))]
			secret, sign_in = login_lines(unit)
	if registration.contact_email:
		people[registration.contact_email] = registration.contact_name
	for email, name in people.items():
		# The password goes only to the email that signs in.
		own = email == unit.email
		more = (
			sign_in if own else sign_in and [_("Only {0} can sign in to the unit page.").format(unit.email)]
		)
		send(
			email,
			subject,
			[_("Hello {0},").format(name), *paragraphs, *more],
			more=buttons,
			secret=secret and own,
		)


def to_manager(team, subject, paragraphs, button):
	"""A team may have no manager. The unit gets the same news with `to_unit`."""
	if not team.manager_email:
		return
	send(
		team.manager_email,
		subject,
		[_("Hello {0},").format(team.manager_name), *paragraphs],
		button,
		team.link(),
	)


def to_committee(subject, paragraphs, path="/committee"):
	send(committee_emails(), subject, paragraphs, _("Open the committee page"), login_url(path))
