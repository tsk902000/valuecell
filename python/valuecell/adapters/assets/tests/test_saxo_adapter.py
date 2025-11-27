"""Unit tests for the Saxo Bank data adapter."""

import unittest

from ..saxo_adapter import SaxoAdapter
from ..types import AssetType, DataSource, Exchange


import asyncio
import datetime
from unittest.mock import AsyncMock, patch

from ..saxo_adapter import SaxoAdapter
from ..types import AssetSearchQuery, AssetType, DataSource, Exchange


class TestSaxoAdapter(unittest.TestCase):
    """Test suite for the SaxoAdapter."""

    def test_initialization(self):
        """Test that the SaxoAdapter can be initialized."""
        adapter = SaxoAdapter(access_token="test_token", testnet=True)
        self.assertEqual(adapter.source, DataSource.SAXO)

    def test_capabilities(self):
        """Test that the adapter reports the correct capabilities."""
        adapter = SaxoAdapter(access_token="test_token", testnet=True)
        capabilities = adapter.get_capabilities()
        self.assertEqual(len(capabilities), 2)
        self.assertEqual(capabilities[0].asset_type, AssetType.STOCK)
        self.assertIn(Exchange.NASDAQ, capabilities[0].exchanges)
        self.assertEqual(capabilities[1].asset_type, AssetType.ETF)
        self.assertIn(Exchange.NYSE, capabilities[1].exchanges)

    @patch("httpx.AsyncClient")
    def test_search_assets(self, MockAsyncClient):
        """Test the search_assets method."""
        mock_response = {
            "Data": [
                {
                    "Identifier": 12345,
                    "Symbol": "AAPL",
                    "AssetType": "Stock",
                    "Description": "Apple Inc.",
                    "ExchangeId": "NASDAQ",
                    "CurrencyCode": "USD",
                }
            ]
        }
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.get = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )

        adapter = SaxoAdapter(access_token="test_token", testnet=True)
        query = AssetSearchQuery(query="Apple", limit=1)
        results = asyncio.run(adapter.search_assets(query))
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].ticker, "NASDAQ:AAPL:STOCK:12345")

    @patch("httpx.AsyncClient")
    def test_get_asset_info(self, MockAsyncClient):
        """Test the get_asset_info method."""
        mock_response = {
            "AssetType": "Stock",
            "Description": "Apple Inc.",
            "ExchangeId": "NASDAQ",
            "CurrencyCode": "USD",
        }
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.get = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )
        adapter = SaxoAdapter(access_token="test_token", testnet=True)
        asset_info = asyncio.run(adapter.get_asset_info("NASDAQ:AAPL:STOCK:123"))
        self.assertEqual(asset_info.ticker, "NASDAQ:AAPL:STOCK:123")

    @patch("httpx.AsyncClient")
    def test_get_real_time_price(self, MockAsyncClient):
        """Test the get_real_time_price method."""
        mock_response = {
            "Data": [
                {
                    "Quote": {"Amount": 150.0},
                    "InstrumentPriceDetails": {"Currency": "USD"},
                    "LastUpdated": "2023-01-01T12:00:00Z",
                }
            ]
        }
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.get = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )
        adapter = SaxoAdapter(access_token="test_token", testnet=True)
        price = asyncio.run(adapter.get_real_time_price("NASDAQ:AAPL:STOCK:123"))
        self.assertEqual(price.price, 150.0)

    @patch("httpx.AsyncClient")
    def test_get_historical_prices(self, MockAsyncClient):
        """Test the get_historical_prices method."""
        mock_response = {
            "Currency": "USD",
            "Data": [
                {
                    "Time": "2023-01-01T12:00:00Z",
                    "Open": 140.0,
                    "High": 145.0,
                    "Low": 135.0,
                    "Close": 150.0,
                    "Volume": 1000,
                }
            ],
        }
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.get = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )
        adapter = SaxoAdapter(access_token="test_token", testnet=True)
        prices = asyncio.run(
            adapter.get_historical_prices(
                "NASDAQ:AAPL:STOCK:123",
                datetime.datetime(2023, 1, 1),
                datetime.datetime(2023, 1, 2),
            )
        )
        self.assertEqual(len(prices), 1)
        self.assertEqual(prices[0].price, 150.0)

    def test_interval_handling(self):
        """Test the _interval_to_horizon method."""
        adapter = SaxoAdapter(access_token="test_token", testnet=True)
        self.assertEqual(adapter._interval_to_horizon("1d"), 1)
        self.assertEqual(adapter._interval_to_horizon("1h"), 6)
        self.assertEqual(adapter._interval_to_horizon("5m"), 10)
        with self.assertRaises(ValueError):
            adapter._interval_to_horizon("unsupported")

    def test_asset_model(self):
        """Test the Asset model's accessor methods."""
        from ..types import Asset, LocalizedName, MarketInfo

        asset = Asset(
            ticker="NASDAQ:AAPL:STOCK:12345",
            asset_type="stock",
            names=LocalizedName(names={"en-US": "Apple Inc."}),
            market_info=MarketInfo(
                exchange="NASDAQ",
                country="US",
                currency="USD",
                timezone="America/New_York",
            ),
        )
        self.assertEqual(asset.get_exchange(), "NASDAQ")
        self.assertEqual(asset.get_symbol(), "AAPL")
        self.assertEqual(asset.get_uic(), 12345)


if __name__ == "__main__":
    unittest.main()
