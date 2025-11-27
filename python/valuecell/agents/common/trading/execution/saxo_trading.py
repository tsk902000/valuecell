"""Saxo Bank execution gateway.

Supports:
- Stock trading
- Order placement, modification, and cancellation
"""

from __future__ import annotations

from typing import Dict, List, Optional

from loguru import logger

from valuecell.agents.common.trading.models import (
    FeatureVector,
    TradeInstruction,
    TxResult,
)
from valuecell.adapters.assets.saxo_utils import get_uic_and_asset_type

from .interfaces import BaseExecutionGateway


import httpx


class SaxoExecutionGateway(BaseExecutionGateway):
    """Execution gateway for Saxo Bank's OpenAPI."""

    def __init__(
        self,
        access_token: str,
        testnet: bool = False,
        **kwargs,
    ) -> None:
        """Initialize Saxo Bank execution gateway.

        Args:
            access_token: OAuth 2.0 access token for authentication
            testnet: Whether to use the testnet/sandbox environment
            **kwargs: Additional configuration parameters
        """
        self.access_token = access_token
        self.testnet = testnet
        self.config = kwargs
        self.logger = logger.bind(gateway="saxo")
        self.base_url = "https://gateway.saxobank.com/sim/openapi" if testnet else "https://gateway.saxobank.com/openapi"
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {self.access_token}"},
            timeout=30.0,
        )

    async def execute(
        self,
        instructions: List[TradeInstruction],
        market_features: Optional[List[FeatureVector]] = None,
    ) -> List[TxResult]:
        """Execute trade instructions on the Saxo Bank platform."""
        results = []
        for instruction in instructions:
            uic, asset_type, _ = get_uic_and_asset_type(instruction.instrument.symbol)
            order = {
                "Uic": uic,
                "AssetType": asset_type,
                "Amount": instruction.quantity,
                "OrderType": "Market"
                if instruction.price_mode == "market"
                else "Limit",
                "AmountType": "Quantity",
                "BuySell": "Buy" if instruction.side.value == "BUY" else "Sell",
            }
            if instruction.price_mode == "limit":
                order["OrderPrice"] = instruction.limit_price
            response = await self.client.post("/trade/v2/orders", json=order)
            response.raise_for_status()
            data = response.json()
            results.append(
                TxResult(
                    instruction_id=instruction.instruction_id,
                    instrument=instruction.instrument.model_dump(),
                    side=instruction.side,
                    requested_qty=instruction.quantity,
                    filled_qty=data.get("Amount", 0),
                    status="filled" if data.get("IsDone") else "partial",
                )
            )
        return results

    async def close(self) -> None:
        """Close the connection and clean up resources."""
        await self.client.aclose()

    async def fetch_balance(self) -> Dict:
        """Fetch account balance from Saxo Bank."""
        response = await self.client.get("/port/v1/balances/me")
        response.raise_for_status()
        return response.json()

    async def fetch_positions(self, symbols: Optional[List[str]] = None) -> List[Dict]:
        """Fetch current positions from Saxo Bank."""
        response = await self.client.get("/port/v1/positions/me")
        response.raise_for_status()
        return response.json().get("Data", [])

    async def cancel_order(self, order_id: str) -> Dict:
        """Cancel an open order."""
        response = await self.client.delete(f"/trade/v2/orders/{order_id}")
        response.raise_for_status()
        return response.json()

    async def fetch_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """Fetch open orders from Saxo Bank."""
        response = await self.client.get("/port/v1/orders/me")
        response.raise_for_status()
        return response.json().get("Data", [])
