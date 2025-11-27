"""Utility functions for the Saxo Bank integration."""

def convert_to_internal_ticker(symbol: str, exchange: str, asset_type: str, uic: int) -> str:
    """Convert Saxo Bank instrument data to internal ticker format."""
    return f"{exchange}:{symbol}:{asset_type.upper()}:{uic}"


def get_uic_and_asset_type(internal_ticker: str) -> (int, str, str):
    """Extract UIC and asset type from internal ticker."""
    parts = internal_ticker.split(":")
    if len(parts) != 4:
        raise ValueError(
            "Invalid internal ticker format for Saxo. Expected EXCHANGE:SYMBOL:ASSETTYPE:UIC"
        )
    return int(parts[3]), parts[2].capitalize(), parts[1]
