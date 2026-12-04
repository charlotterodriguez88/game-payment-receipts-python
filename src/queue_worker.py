import os

from .domain_models import LiveEvent, ModerationItem, Payment, PlayerAsset
from .receipt_sender import issue_receipt


def process_payment(payment: Payment, asset: PlayerAsset, event: LiveEvent,
                    moderation: ModerationItem, transport=None):
    if moderation.asset_id != asset.asset_id or moderation.decision != "approved":
        return None
    recipient = os.environ.get("INFRAI_RECEIPT_TO")
    if transport is None and not recipient:
        raise RuntimeError("INFRAI_RECEIPT_TO is required")
    if transport is None:
        return issue_receipt(payment, asset, event, recipient=recipient)
    return issue_receipt(payment, asset, event, transport, recipient)


if __name__ == "__main__":
    payment = Payment("pay_demo_42", "player42", "4.99", "USD")
    asset = PlayerAsset("asset_7", payment.player_id, "Sky temple", "published")
    event = LiveEvent("event_9", "Saturday arena")
    print(process_payment(payment, asset, event, ModerationItem(asset.asset_id, "approved")))
