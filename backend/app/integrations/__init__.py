"""Factory that picks a live or demo client per marketplace."""
from __future__ import annotations

from ..config import Settings
from .base import MarketplaceClient
from .demo import DemoClient
from .ozon import OzonClient
from .wildberries import WildberriesClient


def build_clients(settings: Settings) -> dict[str, MarketplaceClient]:
    ozon: MarketplaceClient = DemoClient("ozon")
    if settings.ozon_live:
        ozon = OzonClient(settings.ozon_client_id, settings.ozon_api_key)
    wb: MarketplaceClient = DemoClient("wb")
    if settings.wb_live:
        wb = WildberriesClient(settings.wb_token)
    return {"ozon": ozon, "wb": wb}
