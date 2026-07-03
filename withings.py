"""Minimal Withings API client: OAuth2 + body-composition measurement fetching.

Docs: https://developer.withings.com/api-reference/
The Withings token endpoint is non-standard: it uses the OAuth2 URLs below but
requires an `action=requesttoken` form field, and wraps everything in a
`{"status": 0, "body": {...}}` envelope. That trips a lot of people up.

Credentials come from environment variables (the .env / Docker path) OR from a
saved credentials.json (the packaged-app setup-screen path), so the same code
serves both. Tokens and credentials are written to a per-user config dir.
"""

import json
import os
import time
from urllib.parse import urlencode

import requests

import config

AUTHORIZE_URL = "https://account.withings.com/oauth2_user/authorize2"
TOKEN_URL = "https://wbsapi.withings.net/v2/oauth2"
MEASURE_URL = "https://wbsapi.withings.net/measure"
SCOPE = "user.metrics"
DEFAULT_REDIRECT_URI = "http://localhost:8080/callback"

# Withings measurement type IDs -> the field name we expose to the frontend.
# Your scale may not report all of these; missing ones simply won't appear.
TYPE_TO_KEY = {
    1: "weight",         # kg
    5: "fat_free_mass",  # kg  (Withings "lean mass" estimate)
    6: "fat_ratio",      # %   (body fat percentage)
    8: "fat_mass",       # kg
    76: "muscle_mass",   # kg
    77: "hydration",     # kg
    88: "bone_mass",     # kg
    170: "visceral_fat", # index (unitless)
}


# --- Credentials ------------------------------------------------------------

def _load_credentials_file():
    path = config.credentials_file()
    if os.path.exists(path):
        try:
            with open(path) as f:
                return json.load(f)
        except (ValueError, OSError):
            return None
    return None


def get_credentials():
    """Return {client_id, client_secret, redirect_uri} from env or saved file, else None."""
    cid = os.environ.get("WITHINGS_CLIENT_ID")
    csec = os.environ.get("WITHINGS_CLIENT_SECRET")
    redirect = os.environ.get("WITHINGS_REDIRECT_URI")
    if cid and csec:
        return {"client_id": cid, "client_secret": csec,
                "redirect_uri": redirect or DEFAULT_REDIRECT_URI}
    saved = _load_credentials_file()
    if saved and saved.get("client_id") and saved.get("client_secret"):
        return {"client_id": saved["client_id"], "client_secret": saved["client_secret"],
                "redirect_uri": saved.get("redirect_uri") or redirect or DEFAULT_REDIRECT_URI}
    return None


def has_credentials():
    return get_credentials() is not None


def save_credentials(client_id, client_secret, redirect_uri=None):
    data = {
        "client_id": client_id.strip(),
        "client_secret": client_secret.strip(),
        "redirect_uri": (redirect_uri or DEFAULT_REDIRECT_URI).strip(),
    }
    with open(config.credentials_file(), "w") as f:
        json.dump(data, f)


def get_redirect_uri():
    creds = get_credentials()
    if creds:
        return creds["redirect_uri"]
    return os.environ.get("WITHINGS_REDIRECT_URI", DEFAULT_REDIRECT_URI)


def _require_credentials():
    creds = get_credentials()
    if not creds:
        raise RuntimeError("Withings API keys are not set up yet.")
    return creds


# --- OAuth2 -----------------------------------------------------------------

def get_authorize_url(state):
    """Build the URL we send the user to so they can grant access."""
    creds = _require_credentials()
    params = {
        "response_type": "code",
        "client_id": creds["client_id"],
        "scope": SCOPE,
        "redirect_uri": creds["redirect_uri"],
        "state": state,
    }
    return AUTHORIZE_URL + "?" + urlencode(params)


def exchange_code(code):
    """Exchange an authorization code for access + refresh tokens."""
    creds = _require_credentials()
    body = _token_request(creds, {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": creds["redirect_uri"],
    })
    _save_tokens(body)
    return body


def refresh_tokens():
    """Use the stored refresh token to get a fresh access token."""
    creds = _require_credentials()
    tokens = _load_tokens()
    if not tokens:
        raise RuntimeError("Not authenticated; nothing to refresh.")
    body = _token_request(creds, {
        "grant_type": "refresh_token",
        "refresh_token": tokens["refresh_token"],
    })
    _save_tokens(body)
    return body


def _token_request(creds, extra_fields):
    payload = {
        "action": "requesttoken",
        "client_id": creds["client_id"],
        "client_secret": creds["client_secret"],
    }
    payload.update(extra_fields)
    resp = requests.post(TOKEN_URL, data=payload, timeout=30)
    data = resp.json()
    if data.get("status") != 0:
        raise RuntimeError(f"Withings token error (status {data.get('status')}): {data}")
    return data["body"]


# --- Token storage ----------------------------------------------------------

def _save_tokens(body):
    tokens = {
        "access_token": body["access_token"],
        "refresh_token": body["refresh_token"],
        # expires_in is seconds from now (typically 10800 = 3h).
        "expires_at": time.time() + int(body.get("expires_in", 10800)),
    }
    with open(config.tokens_file(), "w") as f:
        json.dump(tokens, f)


def _load_tokens():
    path = config.tokens_file()
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def clear_tokens():
    path = config.tokens_file()
    if os.path.exists(path):
        os.remove(path)


def is_authenticated():
    return _load_tokens() is not None


def _valid_access_token():
    tokens = _load_tokens()
    if not tokens:
        raise RuntimeError("Not authenticated")
    # Refresh a minute before expiry to be safe.
    if time.time() >= tokens["expires_at"] - 60:
        tokens = refresh_tokens()
    return tokens["access_token"]


# --- Data -------------------------------------------------------------------

def get_measurements():
    """Return every weigh-in as an aligned record, oldest-first:

        [{"timestamp": int, "weight": 95.2, "fat_ratio": 22.1, "fat_mass": 21.0, ...}]

    Each record is one weigh-in event, so metrics captured at the same instant
    (e.g. weight + body fat) share a timestamp — which is what lets us compute
    derived metrics like lean mass. Handles pagination automatically."""
    access_token = _valid_access_token()
    meastypes = ",".join(str(t) for t in TYPE_TO_KEY)
    records = []
    offset = None

    while True:
        payload = {
            "action": "getmeas",
            "meastypes": meastypes,  # plural = request several types at once
            "category": 1,  # 1 = real measurements (2 = user goals)
        }
        if offset:
            payload["offset"] = offset

        resp = requests.post(
            MEASURE_URL,
            data=payload,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=30,
        )
        data = resp.json()
        if data.get("status") != 0:
            raise RuntimeError(
                f"Withings measure error (status {data.get('status')}): {data}"
            )

        body = data["body"]
        for grp in body.get("measuregrps", []):
            record = {"timestamp": grp["date"]}
            for m in grp["measures"]:
                key = TYPE_TO_KEY.get(m["type"])
                if key:
                    # Real value = value * 10^unit (unit is usually negative).
                    record[key] = round(m["value"] * (10 ** m["unit"]), 3)
            # Only keep groups that actually carried a body metric.
            if len(record) > 1:
                records.append(record)

        if body.get("more"):
            offset = body.get("offset")
        else:
            break

    records.sort(key=lambda r: r["timestamp"])
    return records
