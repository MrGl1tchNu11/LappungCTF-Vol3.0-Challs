#!/usr/bin/env python3
import argparse
import base64
import csv
import hashlib
import hmac
import json
import os

_WORDS = ["sunshine", "finance", "jakarta", "garuda", "merdeka", "nusantara",
          "cendana", "mahkota", "sriwijaya", "pancasila", "melati", "cakrawala"]


def _d(key, label):
    return hmac.new(key.encode(), label.encode(), hashlib.sha256).digest()


def _hex(d, n):
    return d.hex()[:n]


def _digits(d, n):
    return "".join(str(b % 10) for b in d)[:n].ljust(n, "0")


def _b64(d, n):
    return base64.urlsafe_b64encode(d).decode().rstrip("=")[:n]


def _b32(d, n):
    return base64.b32encode(d).decode().rstrip("=")[:n]


def _acct(d):
    g = _digits(d, 10)
    return f"88{g[:2]}-{g[2:6]}-{g[6:10]}"


def _password(d):
    w = _WORDS[d[0] % len(_WORDS)]
    return f"{w.capitalize()}{1900 + d[1] % 130}{'!@#$'[d[2] % 4]}"


def team_values(key, tid):
    def g(field):
        return _d(key, f"team{tid:02d}:{field}")
    return {
        "P01_treasury_account": _acct(g("P01_treasury_account")),
        "P02_corporate_card_note": _acct(g("P02_corporate_card_note")),
        "P03_kms_master_key": _hex(g("P03_kms_master_key"), 64),
        "P04_internal_signing_key": _hex(g("P04_internal_signing_key"), 48),
        "P06_internal_signing_key": _hex(g("P06_internal_signing_key"), 48),
        "P06_clearing_api_token": "lb_clr_" + _hex(g("P06_clearing_api_token"), 32),
        "P07_direktur_internal_note":
            "Otorisasi dewan komisaris #" + _digits(g("P07a"), 6)
            + "; kode brankas " + _hex(g("P07b"), 8) + ".",
        "P09_direktur_balance": 900000000 + int(_digits(g("P09"), 8)) % 90000000,
        "P10_kms_wrapping_key": _hex(g("P10_kms_wrapping_key"), 48),
        "P10_clearing_api_token": "lb_clr_" + _hex(g("P10_clearing_api_token"), 32),
        "P11_legacy_db_password": _password(g("P11_legacy_db_password")),
        "P12_legacy_admin_password": _password(g("P12_legacy_admin_password")),
        "P13_fintech_demo_secret": _hex(g("P13_fintech_demo_secret"), 48),
        "P05_imds_access_key_id": "ASIA" + _b32(g("P05_akid"), 16),
        "P05_imds_secret_access_key": _b64(g("P05_secret"), 40),
        "P05_imds_token": _b64(g("P05_token1") + g("P05_token2"), 80),
        "P06_jwt_secret": "lb-prod-jwt-" + _hex(g("P06_jwt_secret"), 16),
    }


def parse_teams(spec):
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teams", required=True, help="e.g. 1-20 or 1,2,5-8")
    ap.add_argument("--key", required=True, help="organiser master secret")
    ap.add_argument("--out", default="teams", help="output directory")
    ap.add_argument("--selftest", action="store_true",
                    help="verify team 1's instance stays 130/130 (needs app on 18080)")
    args = ap.parse_args()

    teams = parse_teams(args.teams)
    os.makedirs(args.out, exist_ok=True)
    fields = list(team_values(args.key, teams[0]).keys())

    with open(os.path.join(args.out, "evidence_master.csv"), "w",
              encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["team"] + fields)
        for tid in teams:
            vals = team_values(args.key, tid)
            d = os.path.join(args.out, f"team{tid:02d}")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "evidence.json"), "w",
                      encoding="utf-8", newline="\n") as jf:
                json.dump(vals, jf, indent=2, ensure_ascii=False)
                jf.write("\n")
            w.writerow([f"team{tid:02d}"] + [vals[k] for k in fields])

    print(f"wrote {len(teams)} team(s) to {args.out}/ + evidence_master.csv")
    print("WARNING: evidence_master.csv is organiser-only; never ship it in an image.")


if __name__ == "__main__":
    main()
