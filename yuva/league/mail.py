import frappe
from frappe import _
from frappe.utils import escape_html, get_url

from yuva.league.access import COMMITTEE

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


def send(recipients, subject, paragraphs, button=None, link=None, more=()):
	"""Queue an email. A mail problem is logged and never blocks the registration or the match.

	`more` holds other (button, link) pairs, shown after the first one.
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
			f'background:#7b2d84;color:#ffffff;border-radius:8px;text-decoration:none">{escape_html(text)}</a></p>'
		)
	try:
		frappe.sendmail(recipients=recipients, subject=subject, message=body, delayed=True)
	except Exception:
		frappe.log_error(title="Yuva: email not sent")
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


def to_unit(unit, subject, paragraphs, button=None):
	unit = frappe.get_cached_doc("Yuva Unit", unit)
	if not (unit.email and unit.user and unit.enabled):
		return
	send(
		unit.email,
		subject,
		[_("Hello {0},").format(unit.secretary_name or unit.name), *paragraphs],
		button or _("Open your unit page"),
		login_url("/unit"),
	)


def to_contact(registration, subject, paragraphs, buttons):
	"""Write to the contact person and the unit's own email, each address once.

	An approved unit has a login. Only that email opens the unit page, so the text says which one it is.
	"""
	unit = frappe.get_cached_doc("Yuva Unit", registration.unit)
	people = {}
	if unit.email and unit.user and unit.enabled:
		people[unit.email] = unit.secretary_name or unit.name
		if registration.status == "Approved":
			buttons = [*buttons, (_("Open your unit page"), login_url("/unit"))]
			paragraphs = [*paragraphs, _("The unit page needs a login."), first_time(unit.email)]
	if registration.contact_email:
		people[registration.contact_email] = registration.contact_name
	for email, name in people.items():
		send(email, subject, [_("Hello {0},").format(name), *paragraphs], more=buttons)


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
