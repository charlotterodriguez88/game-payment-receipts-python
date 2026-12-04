import json
import os
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .domain_models import LiveEvent, Payment, PlayerAsset


class InfraiError(RuntimeError):
    pass


def _post(path: str, payload: dict[str, Any], transport: Callable[..., Any] = urlopen) -> dict[str, Any]:
    # Test transports should observe the public endpoint, even when the local
    # runtime injects a proxy URL into the environment.
    base_url = "https://api.infrai.cc"
    if transport is urlopen:
        base_url = os.environ.get("INFRAI_BASE_URL", base_url).rstrip("/")
    key = os.environ["INFRAI_API_KEY"]
    request = Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    for attempt in range(3):
        try:
            response = transport(request, timeout=20)
            envelope = json.loads(response.read().decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(str(error.get("code", "request_rejected")))
            return envelope
        except HTTPError as exc:
            envelope = json.loads(exc.read().decode("utf-8"))
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if exc.code != 429:
                    raise InfraiError(str(error.get("code", "request_rejected")))
            if exc.code != 429 or attempt == 2:
                raise
            time.sleep(float(exc.headers.get("Retry-After", 2 ** attempt)))
        except URLError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise InfraiError("request_rejected")


def issue_receipt(payment: Payment, asset: PlayerAsset, event: LiveEvent,
                  transport: Callable[..., Any] = urlopen,
                  recipient: str | None = None) -> str:
    html = (
        f"<h1>Payment receipt</h1><p>Payment: {payment.payment_id}</p>"
        f"<p>Player: {payment.player_id}</p><p>Amount: {payment.amount} {payment.currency}</p>"
        f"<p>Asset: {asset.title}</p><p>Event: {event.name}</p>"
    )
    pdf = _post("/v1/pdf/generate", {"html": html, "page_size": "A4", "store": True}, transport)
    receipt = pdf["data"]
    email = _post(
        "/v1/email/send",
        {"to": recipient, "subject": "Game payment receipt", "body": str(receipt)},
        transport,
    )
    return str(email["data"]["message_id"])
