"""
Financial normalization functions.

This module provides functions for normalizing prices and currencies,
including currency conversion to USD.
"""

import re
import pandas as pd
from typing import Dict

from .config import CURRENCY_RATES


def normalize_price(price: str, normalized: Dict = None) -> float:
    """
    Normalize price to float.

    Args:
        price: Price to normalize
        normalized: Dictionary to store derived fields (optional, for consistency)

    Returns:
        Normalized price as float

    Examples:
        - "€49.99" → 49.99
        - "1,396" → 1396.0
        - "225 SEK" → 225.0
    """
    if pd.isna(price) or price is None:
        return 0.0

    # Remove currency symbols and formatting
    price_str = str(price)
    price_str = re.sub(r'[^\d.,-]', '', price_str)

    # Handle different decimal separators
    if ',' in price_str and '.' in price_str:
        # Both separators exist - assume comma is thousands, dot is decimal
        price_str = price_str.replace(',', '')
    elif ',' in price_str:
        # Only comma - check if it's decimal or thousands separator
        # European format: 1,234.56 → 1234.56
        # European decimal: 1,23 → 1.23
        parts = price_str.split(',')
        if len(parts) == 2 and len(parts[1]) <= 2:
            # Likely decimal separator
            price_str = price_str.replace(',', '.')
        else:
            # Likely thousands separator
            price_str = price_str.replace(',', '')

    try:
        return float(price_str)
    except ValueError:
        return 0.0


def normalize_currency(currency: str, normalized: Dict = None) -> str:
    """
    Normalize currency code to ISO 4217 format.

    Args:
        currency: Currency to normalize
        normalized: Dictionary to store derived fields

    Returns:
        Normalized currency code (uppercase)

    Examples:
        - "eur" → "EUR"
        - "usd" → "USD"
        - "sek" → "SEK"
    """
    if pd.isna(currency) or currency is None:
        return ""

    currency = str(currency).upper().strip()
    return currency


def normalize_price_to_usd(price: float, currency: str) -> float:
    """
    Convert price to USD using currency conversion rates.

    Args:
        price: Price in original currency
        currency: Currency code

    Returns:
        Price in USD
    """
    if pd.isna(price) or price is None or price == 0:
        return 0.0

    if pd.isna(currency) or currency is None or currency == "":
        return price  # Assume USD if no currency specified

    currency = currency.upper()
    rate = CURRENCY_RATES.get(currency, 1.0)
    return price * rate
