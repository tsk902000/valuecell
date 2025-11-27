"""Saxo Bank adapter for asset data.

This adapter provides integration with Saxo Bank's OpenAPI to fetch stock
market data, including real-time prices and historical data.
"""

import logging
from datetime import datetime
from typing import List, Optional

from .base import AdapterCapability, BaseDataAdapter
from .types import (
    Asset,
    AssetPrice,
    AssetSearchQuery,
    AssetSearchResult,
    AssetType,
    DataSource,
    Exchange,
    LocalizedName,
    MarketInfo,
)
from .saxo_utils import convert_to_internal_ticker, get_uic_and_asset_type

logger = logging.getLogger(__name__)


import httpx


class SaxoAdapter(BaseDataAdapter):
    """Saxo Bank data adapter implementation."""

    def __init__(self, access_token: str, testnet: bool = False, **kwargs):
        """Initialize Saxo Bank adapter."""
        self.access_token = access_token
        self.base_url = (
            "https://gateway.saxobank.com/sim/openapi"
            if testnet
            else "https://gateway.saxobank.com/openapi"
        )
        super().__init__(DataSource.SAXO, **kwargs)
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {self.access_token}"},
            timeout=self.config.get("timeout", 30),
        )

    def _initialize(self) -> None:
        """Initialize Saxo Bank adapter configuration."""
        logger.info("Saxo Bank adapter initialized")

    async def search_assets(self, query: AssetSearchQuery) -> List[AssetSearchResult]:
        """Search for assets using Saxo Bank's OpenAPI."""
        response = await self.client.get(
            "/ref/v1/instruments",
            params={"Keywords": query.query, "AssetTypes": "Stock,Etf", "Limit": query.limit},
        )
        response.raise_for_status()
        data = response.json()
        results = []
        for item in data.get("Data", []):
            results.append(
                AssetSearchResult(
                    ticker=convert_to_internal_ticker(
                        item["Symbol"],
                        item["ExchangeId"],
                        item["AssetType"],
                        item["Identifier"],
                    ),
                    asset_type=item["AssetType"].lower(),
                    names={"en-US": item["Description"]},
                    exchange=item["ExchangeId"],
                    country=item["CurrencyCode"],
                )
            )
        return results

    async def get_asset_info(self, ticker: str) -> Optional[Asset]:
        """Get detailed asset information from Saxo Bank."""
        uic, _, _ = get_uic_and_asset_type(ticker)
        response = await self.client.get(f"/ref/v1/instruments/details/{uic}")
        response.raise_for_status()
        item = response.json()
        return Asset(
            ticker=ticker,
            asset_type=item["AssetType"].lower(),
            names=LocalizedName(names={"en-US": item["Description"]}),
            market_info=MarketInfo(
                exchange=item["ExchangeId"],
                country=item["CurrencyCode"],
                currency=item["CurrencyCode"],
                timezone="UTC",
            ),
        )

    async def get_real_time_price(self, ticker: str) -> Optional[AssetPrice]:
        """Get real-time price data from Saxo Bank."""
        uic, asset_type, _ = get_uic_and_asset_type(ticker)
        response = await self.client.get(
            f"/trade/v1/prices", params={"Uics": uic, "AssetType": asset_type}
        )
        response.raise_for_status()
        data = response.json()
        if not data.get("Data"):
            return None
        item = data["Data"][0]
        return AssetPrice(
            ticker=ticker,
            price=item["Quote"]["Amount"],
            currency=item["InstrumentPriceDetails"]["Currency"],
            timestamp=datetime.fromisoformat(item["LastUpdated"]),
        )

    async def get_historical_prices(
        self,
        ticker: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d",
    ) -> List[AssetPrice]:
        """Get historical price data from Saxo Bank."""
        uic, asset_type, _ = get_uic_and_asset_type(ticker)
        response = await self.client.get(
            f"/chart/v1/charts",
            params={
                "Uic": uic,
                "AssetType": asset_type,
                "Horizon": self._interval_to_horizon(interval),
                "From": start_date.isoformat(),
                "To": end_date.isoformat(),
            },
        )
        response.raise_for_status()
        data = response.json()
        prices = []
        for item in data.get("Data", []):
            prices.append(
                AssetPrice(
                    ticker=ticker,
                    price=item["Close"],
                    currency=data["Currency"],
                    timestamp=datetime.fromisoformat(item["Time"]),
                    open_price=item["Open"],
                    high_price=item["High"],
                    low_price=item["Low"],
                    volume=item["Volume"],
                )
            )
        return prices

    def _interval_to_horizon(self, interval: str) -> int:
        """Convert interval string to Saxo API horizon value."""
        if interval == "1d":
            return 1
        elif interval == "1h":
            return 6
        elif interval == "5m":
            return 10
        else:
            raise ValueError(f"Unsupported interval: {interval}")

    def convert_to_source_ticker(self, internal_ticker: str) -> str:
        """Convert internal ticker to Saxo Bank format."""
        return get_uic_and_asset_type(internal_ticker)

    def convert_to_internal_ticker(
        self, symbol: str, exchange: str, asset_type: str, uic: int
    ) -> str:
        """Convert Saxo Bank ticker to internal format."""
        return convert_to_internal_ticker(symbol, exchange, asset_type, uic)

    def get_capabilities(self) -> List[AdapterCapability]:
        """Get detailed capabilities of Saxo Bank adapter."""
        return [
            AdapterCapability(
                asset_type=AssetType.STOCK,
                exchanges={
                    Exchange.NASDAQ,
                    Exchange.NYSE,
                    Exchange.AMEX,
                    Exchange.SSE,
                    Exchange.SZSE,
                    Exchange.HKEX,
                },
            ),
            AdapterCapability(
                asset_type=AssetType.ETF,
                exchanges={
                    Exchange.NASDAQ,
                    Exchange.NYSE,
                    Exchange.AMEX,
                    Exchange.SSE,
                    Exchange.SZSE,
                    Exchange.HKEX,
                },
            ),
        ]
