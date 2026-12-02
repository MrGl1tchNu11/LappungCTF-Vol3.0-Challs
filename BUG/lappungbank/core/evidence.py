import json
import os

DEFAULTS = {
    "P01_treasury_account": "<team:P01_treasury_account>",
    "P02_corporate_card_note": "<team:P02_corporate_card_note>",
    "P07_direktur_internal_note": "<team:P07_direktur_internal_note>",
    "P09_direktur_balance": "920000000.0",
    "P10_kms_wrapping_key": "<team:P10_kms_wrapping_key>",
    "P10_clearing_api_token": "<team:P10_clearing_api_token>",
    "P12_legacy_admin_password": "<team:P12_legacy_admin_password>",
    "P13_fintech_demo_secret": "<team:P13_fintech_demo_secret>",
    "P03_kms_master_key": "<team:P03_kms_master_key>",
    "P11_legacy_db_password": "<team:P11_legacy_db_password>",
    "P04_internal_signing_key": "<team:P04_internal_signing_key>",
    "P06_internal_signing_key": "<team:P06_internal_signing_key>",
    "P06_clearing_api_token": "<team:P06_clearing_api_token>",
    "P05_imds_access_key_id": "ASIA5F2KQ7LZ3M8N0P1Q",
    "P05_imds_secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYzFAKEKEY000",
    "P05_imds_token": "IQoJb3JpZ2luX2VjEBoaCXVzLWVhc3QtMSJHMEUCIQDfake",
    "P06_jwt_secret": "lb-prod-jwt-9f2a7c41e8b34d5a",
}

_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "data", "evidence.json")


def _load():
    try:
        with open(_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    return {k: data.get(k, v) for k, v in DEFAULTS.items()}


EV = _load()
