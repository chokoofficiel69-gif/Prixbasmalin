"""Fail-closed authorization for Awin tracking links.

A product feed may contain advertisers whose programme is still pending or not joined.
Only a recent, verified Publisher API snapshot can authorize an Awin tracking URL.
Direct HTTPS merchant URLs remain usable without an Awin programme relationship.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import json

UTC = timezone.utc
MAX_STATUS_AGE = timedelta(hours=72)
MAX_FUTURE_SKEW = timedelta(minutes=5)
AWIN_TRACKING_HOSTS = {"awin1.com", "www.awin1.com"}
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATUS_PATH = ROOT / "data" / "awin-sync-status.json"


def parse_utc(value):
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        moment = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def advertiser_id(url):
    """Extract an Awin MID only from an official HTTPS Awin tracking host."""
    try:
        parsed = urlsplit(str(url or ""))
        host = (parsed.hostname or "").lower()
        if parsed.scheme.lower() != "https" or host not in AWIN_TRACKING_HOSTS:
            return None
        query = parse_qs(parsed.query)
        for key in ("m", "awinmid"):
            values = query.get(key) or []
            if values and str(values[0]).isdigit():
                return str(values[0])
    except (TypeError, ValueError):
        return None
    return None


def joined_ids_from_status(status, now=None):
    """Return joined advertiser IDs only from a recent, verified status snapshot.

    None means authorization could not be verified and must fail closed for Awin links.
    An empty set is a valid snapshot proving that no advertiser is joined.
    """
    if not isinstance(status, dict):
        return None
    if status.get("status") != "ok" or status.get("programmes_check_status") != "verified":
        return None
    advertisers = status.get("joined_advertisers")
    if not isinstance(advertisers, list):
        return None
    fetched_at = parse_utc(status.get("fetched_at"))
    reference = now or datetime.now(UTC)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=UTC)
    else:
        reference = reference.astimezone(UTC)
    if fetched_at is None:
        return None
    age = reference - fetched_at
    if age < -MAX_FUTURE_SKEW or age > MAX_STATUS_AGE:
        return None
    return {
        str(item.get("id"))
        for item in advertisers
        if isinstance(item, dict) and str(item.get("id") or "").isdigit()
    }


def load_joined_ids(path=DEFAULT_STATUS_PATH, now=None):
    try:
        status = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return joined_ids_from_status(status, now=now)


def affiliate_link_status(url, joined_ids):
    """Return direct, joined, program_not_joined, authorization_unverified or invalid."""
    try:
        parsed = urlsplit(str(url or ""))
        host = (parsed.hostname or "").lower()
        if parsed.scheme.lower() != "https" or not host:
            return "invalid"
        if host not in AWIN_TRACKING_HOSTS:
            return "direct"
        mid = advertiser_id(url)
        if joined_ids is None:
            return "authorization_unverified"
        if mid is None:
            return "advertiser_id_missing"
        return "joined" if mid in joined_ids else "program_not_joined"
    except (TypeError, ValueError):
        return "invalid"


def affiliate_link_enabled(url, joined_ids):
    return affiliate_link_status(url, joined_ids) in {"direct", "joined"}
