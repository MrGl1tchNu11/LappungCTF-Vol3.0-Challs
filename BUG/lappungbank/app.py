#!/usr/bin/env python3

import argparse
import os
import platform
import sys
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import db, runtime, web
from core.web import Request, Router, html_resp, layout, card
from modules import admin, auth, corp, credit, home, money, partner, settings, social

BASE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(BASE, "static")
REAL_EXEC = False

router = Router()

def _root(req):
    host = req.headers.get("host", "").split(":")[0].lower()
    if host.startswith("www."):
        return corp.handle_home(req)
    if host.startswith("partner."):
        return partner.handle_home(req)
    return web.redirect("/home" if web.current_user(req) else "/login")


router.get(r"/", _root)

router.get(r"/karier/staf-it", corp.handle_careers)
router.get(r"/\.well-known/security\.txt", corp.handle_security_txt)
router.get(r"/assets/app\.js", corp.handle_appjs)
router.get(r"/sitemap\.xml", corp.handle_sitemap)

router.get(r"/disclosure", partner.handle_disclosure)
router.get(r"/developer/apps", partner.handle_developer_apps)
router.post(r"/developer/apps", partner.handle_developer_apps)
router.get(r"/oauth/authorize", partner.handle_authorize)
router.post(r"/oauth/authorize", partner.handle_authorize)
router.post(r"/oauth/token", partner.handle_token)
router.get(r"/oauth/userinfo", partner.handle_userinfo)
router.get(r"/login", auth.handle_login)
router.post(r"/login", auth.handle_login)
router.get(r"/register", auth.handle_register)
router.post(r"/register", auth.handle_register)
router.get(r"/logout", auth.handle_logout)
router.get(r"/forgot", auth.handle_forgot)
router.post(r"/forgot", auth.handle_forgot)
router.get(r"/reset", auth.handle_reset)
router.post(r"/reset", auth.handle_reset)
router.get(r"/otp", auth.handle_otp)
router.post(r"/otp", auth.handle_otp)

router.get(r"/home", home.handle_home)
router.get(r"/search", home.handle_search)

router.get(r"/accounts", money.handle_accounts)
router.get(r"/accounts/statement", money.handle_statement)
router.get(r"/accounts/export", money.handle_accounts_export)
router.get(r"/accounts/import", money.handle_account_import)
router.post(r"/accounts/import", money.handle_account_import)
router.get(r"/accounts/sync", money.handle_account_sync)
router.post(r"/accounts/sync", money.handle_account_sync)
router.get(r"/accounts/(?P<aid>\d+)", money.handle_account)
router.post(r"/accounts/(?P<aid>\d+)", money.handle_account_update)
router.get(r"/accounts/(?P<aid>\d+)/statement", money.handle_statement)
router.get(r"/accounts/(?P<aid>\d+)/unlink", money.handle_account_unlink)

router.get(r"/savings", money.handle_savings)
router.post(r"/savings/new", money.handle_savings_new)
router.get(r"/savings/(?P<sid>\d+)", money.handle_savings_detail)
router.post(r"/savings/(?P<sid>\d+)/deposit", money.handle_savings_deposit)
router.post(r"/savings/(?P<sid>\d+)/withdraw", money.handle_savings_withdraw)
router.get(r"/savings/(?P<sid>\d+)/close", money.handle_savings_close)

router.get(r"/bills", money.handle_bills)
router.get(r"/bills/export", money.handle_bills_export)
router.post(r"/bills/import", money.handle_bills_import)
router.post(r"/bills/autopay", money.handle_bills_autopay)
router.get(r"/bills/(?P<bid>\d+)", money.handle_bill)
router.post(r"/bills/(?P<bid>\d+)/pay", money.handle_bill_pay)

router.get(r"/credit", credit.handle_credit)
router.get(r"/credit/(?P<cid>\d+)/freeze", credit.handle_card_freeze)
router.get(r"/credit/(?P<cid>\d+)/txns", credit.handle_card_txns)
router.get(r"/credit/(?P<cid>\d+)/statement", credit.handle_card_statement)
router.post(r"/credit/(?P<cid>\d+)/pin", credit.handle_card_pin)
router.post(r"/credit/(?P<cid>\d+)/limit", credit.handle_card_limit)
router.get(r"/credit/(?P<cid>\d+)", credit.handle_card)

router.get(r"/loans", credit.handle_loans)
router.get(r"/loans/apply", credit.handle_loan_apply)
router.post(r"/loans/apply", credit.handle_loan_apply)
router.get(r"/loans/docs", credit.handle_loan_doc_get)
router.post(r"/loans/(?P<lid>\d+)/approve", credit.handle_loan_approve)
router.post(r"/loans/(?P<lid>\d+)/pay", credit.handle_loan_pay)
router.post(r"/loans/(?P<lid>\d+)/docs", credit.handle_loan_docs)
router.get(r"/loans/(?P<lid>[^/]+)", credit.handle_loan)

router.get(r"/invest", credit.handle_invest)
router.post(r"/invest/buy", credit.handle_invest_buy)
router.post(r"/invest/sell", credit.handle_invest_sell)
router.get(r"/invest/quote", credit.handle_quote)
router.get(r"/invest/export", credit.handle_invest_export)
router.get(r"/invest/orders/(?P<oid>\d+)", credit.handle_order)

router.get(r"/contacts", social.handle_contacts)
router.post(r"/contacts", social.handle_contact_new)
router.get(r"/contacts/export", social.handle_contacts_export)
router.get(r"/contacts/import", social.handle_contacts_import)
router.post(r"/contacts/import", social.handle_contacts_import)
router.get(r"/contacts/(?P<cid>\d+)", social.handle_contact)
router.get(r"/contacts/(?P<cid>\d+)/delete", social.handle_contact_delete)

router.get(r"/transfer", money.handle_transfer)
router.post(r"/transfer", money.handle_transfer)
router.post(r"/transfer/confirm", money.handle_transfer_confirm)
router.get(r"/transfer/lookup", money.handle_transfer_lookup)
router.get(r"/transfer/export", money.handle_transfer_export)
router.get(r"/transfer/(?P<tid>\d+)/receipt", money.handle_transfer_receipt)

router.get(r"/messages", social.handle_messages)
router.post(r"/messages/compose", social.handle_compose)
router.post(r"/messages/preview", social.handle_preview)
router.get(r"/messages/export", social.handle_messages_export)
router.get(r"/messages/(?P<mid>\d+)", social.handle_message)
router.get(r"/messages/(?P<mid>\d+)/attachment", social.handle_attachment)

router.get(r"/settings", settings.handle_settings)
router.post(r"/settings/profile", settings.handle_profile_update)
router.get(r"/settings/password", settings.handle_password)
router.post(r"/settings/password", settings.handle_password)
router.get(r"/settings/apikeys", settings.handle_apikeys)
router.get(r"/settings/sessions", settings.handle_sessions)
router.get(r"/settings/security", settings.handle_security)
router.post(r"/settings/security", settings.handle_security)

router.get(r"/admin", admin.handle_admin)
router.get(r"/admin/users", admin.handle_admin_users)
router.post(r"/admin/users/(?P<uid>\d+)/role", admin.handle_admin_role)
router.post(r"/admin/users/(?P<uid>\d+)/delete", admin.handle_admin_delete)
router.get(r"/admin/export", admin.handle_admin_export)
router.get(r"/admin/impersonate", admin.handle_impersonate)
router.get(r"/admin/audit", admin.handle_audit)
router.get(r"/admin/settings", admin.handle_admin_settings)
router.post(r"/admin/settings", admin.handle_admin_settings)

router.get(r"/api", admin.handle_api_doc)
router.get(r"/api/v1/login", admin.handle_api_login)
router.post(r"/api/v1/login", admin.handle_api_login)
router.get(r"/api/v1/me", admin.handle_api_me)
router.get(r"/api/v1/admin/config", admin.handle_api_config)
router.get(r"/api/v1/users/(?P<uid>[^/]+)", admin.handle_api_user)
router.get(r"/api/v1/accounts", admin.handle_api_accounts)
router.get(r"/api/v1/cards", admin.handle_api_cards)
router.get(r"/api/v1/loans", admin.handle_api_loans)
router.get(r"/api/v1/transfers", admin.handle_api_transfers)
router.post(r"/api/v1/transfers", admin.handle_api_transfers)
router.get(r"/api/v2/graphql", admin.handle_graphql)
router.post(r"/api/v2/graphql", admin.handle_graphql)

router.get(r"/debug", home.handle_debug)
router.get(r"/debug/sql", home.handle_debug_sql)
router.get(r"/debug/source", home.handle_debug_source)
router.get(r"/health", home.handle_health)
router.get(r"/backup/(?P<name>[^/]+)", home.handle_backup)
router.get(r"/redirect", home.handle_redirect)
router.get(r"/uploads/", home.handle_uploads_index)
router.get(r"/uploads/(?P<name>.+)", home.handle_upload_file)
router.get(r"/legacy/php-status", home.handle_legacy_php)
router.get(r"/legacy/panos", home.handle_legacy_panos)
router.get(r"/legacy/php", home.handle_legacy_phpcgi)
router.get(r"/legacy/ajp", home.handle_legacy_ajp)


def route_decoy(name):
    return lambda req: home.handle_decoy(req, name)


for _path, _name in ((r"/\.env", ".env"), (r"/\.git/config", ".git/config"),
                     (r"/robots\.txt", "robots.txt"), (r"/server-status", "server-status")):
    router.get(_path, route_decoy(_name))


class Handler(BaseHTTPRequestHandler):
    server_version = "LappungBank/2.0.0"
    sys_version = "(Werkzeug/2.2.3, Python/" + platform.python_version() + ")"

    def _run(self, method):
        parsed = urllib.parse.urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        req = Request(method, parsed.path, parsed.query, dict(self.headers.items()), body,
                      self.client_address[0])
        if req.path.startswith("/static/"):
            return self._static(req.path.split("/static/", 1)[1])
        try:
            resp = router.dispatch(req)
        except Exception:
            tb = traceback.format_exc()
            resp = html_resp(layout("500", card("Internal Server Error",
                                                f"<pre class='out'>{tb}</pre>"), None, ""), 500)
        payload = resp.get("body", "")
        if isinstance(payload, str):
            payload = payload.encode()
        self.send_response(resp.get("status", 200))
        for k, v in resp.get("headers", {}).items():
            self.send_header(k, v)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if method != "HEAD":
            self.wfile.write(payload)

    def _static(self, name):
        path = os.path.join(STATIC, os.path.basename(name))
        if not os.path.exists(path):
            self.send_response(404)
            self.end_headers()
            return
        ctype = "text/css" if path.endswith(".css") else "application/javascript"
        with open(path, "rb") as fh:
            data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._run("GET")

    def do_HEAD(self):
        self._run("HEAD")

    def do_POST(self):
        self._run("POST")

    def do_PUT(self):
        name = self.path.split("/uploads/", 1)[-1]
        if self.path.startswith("/uploads/") and name:
            length = int(self.headers.get("Content-Length") or 0)
            data = self.rfile.read(length)
            with open(os.path.join(BASE, "data", "uploads", os.path.basename(name)), "wb") as fh:
                fh.write(data)
            self.send_response(201)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._run("PUT")

    def do_DELETE(self):
        self._run("DELETE")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
        self.send_header("Access-Control-Allow-Headers",
                         self.headers.get("Access-Control-Request-Headers", "*"))
        self.end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--real-exec", action="store_true")
    args = ap.parse_args()

    global REAL_EXEC
    REAL_EXEC = args.real_exec
    runtime.REAL_EXEC = args.real_exec

    db.init()
    os.makedirs(os.path.join(BASE, "data", "uploads"), exist_ok=True)
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    print("=" * 66)
    print(" LappungBank 2.0.0 - intentionally vulnerable training build")
    print(" 208 findings in VULNS.md | selftest.py for verification")
    print(f" http://{args.host}:{args.port}/login")
    print(" nasabah alice/alice123  staff sari/sari123  admin admin/admin123")
    print("=" * 66)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
