app_name = "yuva"
app_title = "Yuva"
app_publisher = "zoul"
app_description = "yuvathiruvallur app"
app_email = "muhammadmp77@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "yuva",
# 		"logo": "/assets/yuva/logo.png",
# 		"title": "Yuva",
# 		"route": "/yuva",
# 		"has_permission": "yuva.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `yuva/dock/yuva/yuva.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/yuva/css/yuva.css"
# app_include_js = "/assets/yuva/js/yuva.js"

# include js, css files in header of web template
# web_include_css = "/assets/yuva/css/yuva.css"
# web_include_js = "/assets/yuva/js/yuva.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "yuva/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "yuva/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "yuva.utils.jinja_methods",
# 	"filters": "yuva.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "yuva.install.before_install"
# after_install = "yuva.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "yuva.uninstall.before_uninstall"
# after_uninstall = "yuva.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "yuva.utils.before_app_install"
# after_app_install = "yuva.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "yuva.utils.before_app_uninstall"
# after_app_uninstall = "yuva.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "yuva.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "yuva.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "yuva.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["yuva.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"yuva.tasks.all"
# 	],
# 	"daily": [
# 		"yuva.tasks.daily"
# 	],
# 	"hourly": [
# 		"yuva.tasks.hourly"
# 	],
# 	"weekly": [
# 		"yuva.tasks.weekly"
# 	],
# 	"monthly": [
# 		"yuva.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "yuva.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "yuva.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "yuva.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "yuva.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["yuva.utils.before_request"]
# after_request = ["yuva.utils.after_request"]

# Job Events
# ----------
# before_job = ["yuva.utils.before_job"]
# after_job = ["yuva.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"yuva.auth.validate"
# ]

# on_social_login = "yuva.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []


after_install = "yuva.install.after_install"
after_migrate = "yuva.install.make_roles"

# The Vue app in /frontend answers every address under /yuva-champions-league
website_route_rules = [
	{"from_route": "/yuva-champions-league/<path:app_path>", "to_route": "yuva-champions-league"}
]
# The first address. Links, QR codes and emails that were already sent still use it.
website_redirects = [{"source": r"/league(/.*)?", "target": r"/yuva-champions-league\1"}]

add_to_apps_screen = [
	{
		"name": "yuva",
		"logo": "/assets/yuva/images/logo.png",
		"title": "Yuva League",
		"route": "/yuva-champions-league/committee",
		"has_permission": "yuva.league.access.is_committee",
	}
]

# Where people land after they sign in, or set a password, on Frappe's login page
role_home_page = {
	"Unit Representative": "yuva-champions-league/start",
	"Match Scorer": "yuva-champions-league/start",
}
