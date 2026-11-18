"""A pretend M-Pesa. Nothing here talks to Safaricom."""

import os
import re
import secrets
import string
import time

PHONE_PATTERN = re.compile(r"^(07|01|2547|2541)\d+")
CANCEL_PIN = "0000"


def normalise_phone(raw: str) -> str:
    return raw.strip().replace(" ", "").lstrip("+")


def is_valid_phone(phone: str) -> bool:
    return bool(PHONE_PATTERN.match(phone))


def receipt_number() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "S" + "".join(secrets.choice(alphabet) for _ in range(9))


def stk_push(pin: str) -> tuple[bool, str]:
    """Simulate the customer answering the M-Pesa prompt on their phone."""
    time.sleep(float(os.environ.get("MPESA_DELAY_SECONDS", "2")))
    if not re.fullmatch(r"\d{4}", pin):
        return False, "The M-Pesa PIN must be 4 digits."
    if pin == CANCEL_PIN:
        return False, "The payment was cancelled on the phone."
    return True, receipt_number()
