from dataclasses import dataclass


@dataclass(frozen=True)
class PlayerAsset:
    asset_id: str
    player_id: str
    title: str
    status: str


@dataclass(frozen=True)
class LiveEvent:
    event_id: str
    name: str


@dataclass(frozen=True)
class ModerationItem:
    asset_id: str
    decision: str


@dataclass(frozen=True)
class Payment:
    payment_id: str
    player_id: str
    amount: str
    currency: str

