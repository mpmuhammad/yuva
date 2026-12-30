import io
import os

import frappe
from frappe import _
from PIL import Image
from pypdf import PdfReader

MB = 1024 * 1024
RULES = {
	"payment_proof": (("jpg", "png", "pdf"), 2 * MB),
	"affidavit": (("jpg", "pdf"), 5 * MB),
	"photo": (("jpg", "png"), MB // 2),
	"id_proof": (("jpg", "png", "pdf"), 2 * MB),
	"logo": (("png", "jpg"), MB),
	"affidavit_format": (("pdf",), 5 * MB),
}


def kind_of(content):
	"""The real type, read from the content. The file name can say anything."""
	if content.startswith(b"\xff\xd8\xff"):
		return "jpg"
	if content.startswith(b"\x89PNG\r\n\x1a\n"):
		return "png"
	if content.startswith(b"%PDF-"):
		return "pdf"
	return None


def readable(size):
	return f"{size // MB} MB" if size >= MB else f"{size // 1024} KB"


def check(field, content):
	kinds, limit = RULES[field]
	if not content:
		frappe.throw(_("The file is empty."))
	if len(content) > limit:
		frappe.throw(_("The file is too large. The limit is {0}.").format(readable(limit)))
	kind = kind_of(content)
	if kind not in kinds:
		frappe.throw(_("Use one of these file types: {0}.").format(", ".join(k.upper() for k in kinds)))
	try:
		if kind == "pdf":
			len(PdfReader(io.BytesIO(content)).pages)
		else:
			Image.open(io.BytesIO(content)).verify()
	except Exception:
		frappe.throw(_("This file cannot be opened. Take the picture or scan again."))
	return kind


def store(doc, field, private=True):
	"""Save the uploaded file on `doc.field` and remove the file it replaces."""
	upload = frappe.request.files.get("file") if frappe.request else None
	if not upload:
		frappe.throw(_("Choose a file."))
	limit = RULES[field][1]
	return save(doc, field, upload.filename, upload.stream.read(limit + 1), private)


def save(doc, field, filename, content, private=True):
	kind = check(field, content)
	stem = os.path.splitext(os.path.basename(filename or field))[0][:60] or field
	old = doc.get(field)
	new = frappe.get_doc(
		doctype="File",
		file_name=f"{stem}.{kind}",
		attached_to_doctype=doc.doctype,
		attached_to_name=doc.name,
		attached_to_field=field,
		is_private=int(private),
		content=content,
	).insert(ignore_permissions=True)
	doc.set(field, new.file_url)
	remove(doc, field, old, keep=new.name)
	return new.file_url


def remove(doc, field, url, keep=None):
	if not url:
		return
	filters = {
		"file_url": url,
		"attached_to_doctype": doc.doctype,
		"attached_to_name": doc.name,
		"attached_to_field": field,
	}
	for name in frappe.get_all("File", filters=filters, pluck="name"):
		if name != keep:
			frappe.delete_doc("File", name, ignore_permissions=True, force=True)
