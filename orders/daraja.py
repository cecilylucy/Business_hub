import base64
import math

import requests
from django.conf import settings
from django.utils import timezone


class DarajaError(Exception):
    pass


def _access_token():
    try:
        response = requests.get(
            f"{settings.MPESA_BASE_URL}/oauth/v1/generate",
            params={"grant_type": "client_credentials"},
            auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET),
            timeout=15,
        )
        response.raise_for_status()
        return response.json()["access_token"]
    except (requests.RequestException, KeyError, ValueError):
        raise DarajaError("Could not authenticate with M-Pesa. Check your consumer key and secret.")


def stk_push(order, phone):
    token = _access_token()
    timestamp = timezone.localtime().strftime("%Y%m%d%H%M%S")
    raw_password = f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}"
    payload = {
        "BusinessShortCode": settings.MPESA_SHORTCODE,
        "Password": base64.b64encode(raw_password.encode()).decode(),
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": max(1, math.ceil(order.total)),
        "PartyA": phone,
        "PartyB": settings.MPESA_SHORTCODE,
        "PhoneNumber": phone,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": order.order_number[:12],
        "TransactionDesc": "Order payment",
    }
    try:
        response = requests.post(
            f"{settings.MPESA_BASE_URL}/mpesa/stkpush/v1/processrequest",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=20,
        )
        data = response.json()
    except (requests.RequestException, ValueError):
        raise DarajaError("M-Pesa did not respond. Please try again in a moment.")
    if str(data.get("ResponseCode")) != "0":
        raise DarajaError(
            data.get("errorMessage") or data.get("ResponseDescription") or "M-Pesa rejected the request."
        )
    return data
