# Copyright (c) 2024, Chien and contributors
# For license information, please see license.txt
"""Context cho www page /dp — portal NVBH (SPA)."""

import frappe

from salep.api.npp_manage import npp_customer_of
from salep.asset_renderer import asset_base

# Mốc build của shell /dp — shell.js so với BUILD của nó; lệch → banner tải lại
# (chống shell cũ bị cache, doc/08 §8). Đổi giá trị này khi đổi route/shell.
SHELL_BUILD = "dp-path-r3"


def _is_npp(user):
    """NPP = nhà phân phối. Nhận diện bằng: role phân phối, hoặc là Portal User
    (tài khoản cổng) của một Customer. Dùng để hiện nút 'Về portal NPP'."""
    if not user or user in ("Guest", "Administrator"):
        return False
    if set(frappe.get_roles(user)) & {"Distributor", "NPP", "Nhà phân phối"}:
        return True
    try:
        return bool(frappe.db.exists("Portal User", {"user": user, "parenttype": "Customer"}))
    except Exception:
        return False


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=/dp"
        raise frappe.Redirect

    context.no_cache = 1
    context.add_breadcrumbs = 0

    roles = set(frappe.get_roles())
    profile = frappe.db.get_value(
        "Sales Staff Profile",
        {"user": frappe.session.user},
        ["name", "full_name", "distributor"],
        as_dict=True,
    )

    context.dp_user = frappe.session.user
    context.dp_full_name = (profile and profile.full_name) or frappe.utils.get_fullname() or frappe.session.user
    context.dp_staff_id = (profile and profile.name) or ""
    context.dp_distributor = (profile and profile.distributor) or ""
    context.dp_is_manager = 1 if roles & {"Channel Manager", "System Manager"} else 0
    context.dp_is_staff = 1 if "Sales Staff" in roles else 0
    context.dp_has_profile = 1 if profile else 0
    # Chủ NPP (User.custom_customer / Portal User) → tab Quản lý NPP trên /dp (doc/08 §6).
    npp_customer = npp_customer_of(frappe.session.user) or ""
    context.dp_npp_customer = npp_customer
    context.dp_is_npp_owner = 1 if npp_customer else 0
    context.dp_is_npp = 1 if (npp_customer or _is_npp(frappe.session.user)) else 0
    context.shell_build = SHELL_BUILD
    context.asset_base = asset_base()  # mọi tệp giao diện nạp từ /dp-assets/<băm nội dung các tệp>/…
    context.csrf_token = frappe.sessions.get_csrf_token()
    return context
