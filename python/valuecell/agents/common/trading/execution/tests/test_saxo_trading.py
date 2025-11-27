"""Unit tests for the Saxo Bank execution gateway."""

import unittest

from ..saxo_trading import SaxoExecutionGateway


import asyncio
from unittest.mock import AsyncMock, patch

from ..saxo_trading import SaxoExecutionGateway
from ...models import InstrumentRef, TradeInstruction, TradeSide


class TestSaxoExecutionGateway(unittest.TestCase):
    """Test suite for the SaxoExecutionGateway."""

    def test_initialization(self):
        """Test that the SaxoExecutionGateway can be initialized."""
        gateway = SaxoExecutionGateway(access_token="test_token")
        self.assertEqual(gateway.access_token, "test_token")
        self.assertFalse(gateway.testnet)

    @patch("httpx.AsyncClient")
    def test_execute(self, MockAsyncClient):
        """Test the execute method."""
        mock_response = {"Amount": 10, "IsDone": True}
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.post = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )

        gateway = SaxoExecutionGateway(access_token="test_token")
        instruction = TradeInstruction(
            instruction_id="123",
            compose_id="456",
            instrument=InstrumentRef(symbol="NASDAQ:AAPL:STOCK:123"),
            side=TradeSide.BUY,
            quantity=10,
        )
        results = asyncio.run(gateway.execute([instruction]))
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].filled_qty, 10)

    @patch("httpx.AsyncClient")
    def test_execute_limit_order(self, MockAsyncClient):
        """Test the execute method with a limit order."""
        mock_response = {"Amount": 10, "IsDone": True}
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.post = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )

        gateway = SaxoExecutionGateway(access_token="test_token")
        instruction = TradeInstruction(
            instruction_id="123",
            compose_id="456",
            instrument=InstrumentRef(symbol="NASDAQ:AAPL:STOCK:123"),
            side=TradeSide.BUY,
            quantity=10,
            price_mode="limit",
            limit_price=150.0,
        )
        results = asyncio.run(gateway.execute([instruction]))
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].filled_qty, 10)
        mock_client_instance.post.assert_called_with(
            "/trade/v2/orders",
            json={
                "Uic": 123,
                "AssetType": "Stock",
                "Amount": 10,
                "OrderType": "Limit",
                "AmountType": "Quantity",
                "BuySell": "Buy",
                "OrderPrice": 150.0,
            },
        )

    @patch("httpx.AsyncClient")
    def test_fetch_balance(self, MockAsyncClient):
        """Test the fetch_balance method."""
        mock_response = {"CashBalance": 10000}
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.get = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )
        gateway = SaxoExecutionGateway(access_token="test_token")
        balance = asyncio.run(gateway.fetch_balance())
        self.assertEqual(balance["CashBalance"], 10000)

    @patch("httpx.AsyncClient")
    def test_fetch_positions(self, MockAsyncClient):
        """Test the fetch_positions method."""
        mock_response = {"Data": [{"PositionId": "123"}]}
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.get = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )
        gateway = SaxoExecutionGateway(access_token="test_token")
        positions = asyncio.run(gateway.fetch_positions())
        self.assertEqual(len(positions), 1)

    @patch("httpx.AsyncClient")
    def test_cancel_order(self, MockAsyncClient):
        """Test the cancel_order method."""
        mock_response = {"OrderId": "123"}
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.delete = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )
        gateway = SaxoExecutionGateway(access_token="test_token")
        result = asyncio.run(gateway.cancel_order("123"))
        self.assertEqual(result["OrderId"], "123")

    @patch("httpx.AsyncClient")
    def test_fetch_open_orders(self, MockAsyncClient):
        """Test the fetch_open_orders method."""
        mock_response = {"Data": [{"OrderId": "123"}]}
        mock_client_instance = MockAsyncClient.return_value
        mock_client_instance.get = AsyncMock(
            return_value=AsyncMock(
                json=lambda: mock_response, raise_for_status=lambda: None
            )
        )
        gateway = SaxoExecutionGateway(access_token="test_token")
        orders = asyncio.run(gateway.fetch_open_orders())
        self.assertEqual(len(orders), 1)


if __name__ == "__main__":
    unittest.main()
