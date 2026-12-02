import os
import urllib.parse

from core import db, web
from core.web import (badge, card, credit_card, donut, esc, flash, html_resp, json_resp,
                      layout, pre, redirect, rupiah, short, sparkline, stat, table)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BASE, "data", "uploads")
DATA_DIR = os.path.join(BASE, "data")


def guard(req):
    u = web.current_user(req)
    if not u:
        return None, redirect("/login?next=" + urllib.parse.quote(req.raw_path))
    return u, None


def admin_guard(req, user):
    if not web.is_admin(req, user):
        return html_resp(layout("403", card("403 Forbidden",
                                            "<p>Akses ditolak. Halaman ini untuk admin.</p>"),
                                user, ""), 403)
    return None


def toast(req):
    return flash(req.query.get("msg", ""), "ok")


def page(req, title, body, active, action=""):
    user, deny = guard(req)
    if deny:
        return deny
    return html_resp(layout(title, body, user, active, action=action))


def owner(req, user, key="user"):
    return req.query.get(key, str(user["id"]))


def money(v):
    return rupiah(v)
