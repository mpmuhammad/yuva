import io
import os

import frappe
from frappe import _
from PIL import Image, ImageOps
from pypdf import PdfReader

MB = 1024 * 1024
RULES = {
	"payment_proof": (("jpg", "png", "pdf"), 2 * MB),
	"affidavit": (("jpg", "pdf"), 5 * MB),
	# Any size is welcome: the page and `shrink` make it small. This only stops misuse of the open link.
	"photo": (("jpg", "png", "webp"), 50 * MB),
	"club_logo": (("jpg", "png", "webp"), 50 * MB),
	"logo": (("jpg", "png", "webp"), 50 * MB),
	"id_proof": (("jpg", "png", "pdf"), 2 * MB),
	"affidavit_format": (("pdf",), 5 * MB),
}


def kind_of(content):
	"""The real type, read from the content. The file name can say anything."""
	if content.startswith(b"\xff\xd8\xff"):
		return "jpg"
	if content.startswith(b"\x89PNG\r\n\x1a\n"):
		return "png"
	if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
		return "webp"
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


def trim(image):
	"""Cut the empty edges off a logo, so that a logo on a full page does not look tiny."""
	image = image.convert("RGBA")
	seen = image.getchannel("A")
	if seen.getextrema()[0] == 255:
		light = ImageOps.invert(image.convert("L"))
		seen = light.point(lambda v: 255 if v > 24 else 0)
	box = seen.getbbox()
	return image.crop(box) if box else image


def shrink(content, side, keep_clear=False):
	"""A picture of at most `side` pixels, turned the right way up. A logo keeps its clear background."""
	image = Image.open(io.BytesIO(content))
	image.draft("RGB", (side, side))
	image = ImageOps.exif_transpose(image)
	if keep_clear:
		image = trim(image)
	image.thumbnail((side, side))
	out = io.BytesIO()
	if keep_clear:
		image.save(out, "PNG", optimize=True)
		return out.getvalue()
	if image.mode != "RGB":
		clear = image.convert("RGBA")
		image = Image.new("RGB", clear.size, "white")
		image.paste(clear, mask=clear.getchannel("A"))
	image.save(out, "JPEG", quality=85, optimize=True)
	return out.getvalue()


def store(doc, field, private=True, name="file"):
	"""Save the uploaded file on `doc.field` and remove the file it replaces."""
	upload = sent(name)
	if not upload:
		frappe.throw(_("Choose a file."))
	limit = RULES[field][1]
	return save(doc, field, upload.filename, upload.stream.read(limit + 1), private)


def sent(name):
	return frappe.request.files.get(name) if frappe.request else None


def save(doc, field, filename, content, private=True):
	kind = check(field, content)
	if field == "photo":
		kind, content = "jpg", shrink(content, 1600)
	elif field == "club_logo":
		kind, content = "png", shrink(content, 512, keep_clear=True)
	elif field == "logo":
		kind, content = "png", shrink(content, 1600, keep_clear=True)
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
