import frappe
from frappe import _
from frappe.utils import escape_html, get_url

from yuva.league.access import COMMITTEE

SIGN_IN_MINUTES = 60 * 24


def committee_emails():
	users = frappe.get_all("Has Role", filters={"role": COMMITTEE, "parenttype": "User"}, pluck="parent")
	return frappe.get_all(
		"User", filters={"name": ["in", users], "enabled": 1, "email": ["is", "set"]}, pluck="email"
	)


def send(recipients, subject, paragraphs, button=None, link=None):
	"""Queue an email. A mail problem is logged and never blocks the registration or the match."""
	recipients = [r for r in ([recipients] if isinstance(recipients, str) else recipients) if r]
	if not recipients:
		return
	body = "".join(f"<p>{escape_html(p)}</p>" for p in paragraphs if p)
	if link:
		body += (
			f'<p><a href="{escape_html(link)}" style="display:inline-block;padding:12px 20px;'
			f'background:#0b7a3b;color:#ffffff;border-radius:8px;text-decoration:none">{escape_html(button)}</a></p>'
		)
	try:
		frappe.sendmail(recipients=recipients, subject=subject, message=body, delayed=True)
	except Exception:
		frappe.log_error(title="Yuva: email not sent")
		frappe.clear_last_message()


def sign_in_link(user, to="/league/branch"):
	"""A one-time link. The page asks for a tap, so mail scanners that open links do not use it up."""
	key = frappe.generate_hash(length=40)
	frappe.cache.set_value(
		f"yuva_sign_in:{key}", {"user": user, "to": to}, expires_in_sec=SIGN_IN_MINUTES * 60
	)
	return get_url(f"/league/sign-in?key={key}")


def to_branch(registration, subject, paragraphs, button=None):
	send(
		registration.email,
		subject,
		[_("Hello {0},").format(registration.secretary_name), *paragraphs],
		button or _("Open your branch page"),
		sign_in_link(registration.user),
	)


def to_committee(subject, paragraphs, path="/league/committee"):
	send(committee_emails(), subject, paragraphs, _("Open the committee page"), get_url(path))
