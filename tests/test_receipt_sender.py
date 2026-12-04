import os

from src.domain_models import LiveEvent, ModerationItem, Payment, PlayerAsset
from src.queue_worker import process_payment


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body.encode("utf-8")


def test_only_approved_assets_issue_a_message():
    os.environ["INFRAI_API_KEY"] = "test-key"
    calls = []

    def transport(request, timeout):
        calls.append(request.full_url)
        if request.full_url.endswith("/pdf/generate"):
            return FakeResponse('{"ok":true,"data":{"pdf":"receipt"},"metadata":{}}')
        return FakeResponse('{"ok":true,"data":{"message_id":"msg_1"},"metadata":{}}')

    payment = Payment("pay_1", "player_1", "2.00", "USD")
    asset = PlayerAsset("asset_1", "player_1", "Badge", "published")
    event = LiveEvent("event_1", "Launch")
    assert process_payment(payment, asset, event, ModerationItem("asset_1", "approved"), transport) == "msg_1"
    assert process_payment(payment, asset, event, ModerationItem("asset_1", "pending"), transport) is None
    assert calls == ["https://api.infrai.cc/v1/pdf/generate", "https://api.infrai.cc/v1/email/send"]
