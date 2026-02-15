"""
Identifier normalization functions.

This module provides normalization functions for product identifiers like
GTIN (Global Trade Item Number) and MPN (Manufacturer Part Number).
"""

import re
import pandas as pd
from typing import Dict


def normalize_gtin(gtin: str, normalized: Dict = None) -> str:
    """
    Normalize GTIN (Global Trade Item Number).

    Args:
        gtin: GTIN to normalize
        normalized: Dictionary to store derived fields

    Returns:
        Normalized GTIN (digits only)

    Examples:
        - "0123456789012" → "0123456789012"
        - "0123-4567-8901-2" → "0123456789012"
    """
    if pd.isna(gtin) or gtin is None:
        return ""

    gtin = str(gtin)
    # Remove all non-digit characters
    gtin = re.sub(r'\D', '', gtin)
    return gtin


def normalize_mpn(mpn: str, normalized: Dict = None) -> str:
    """
    Normalize MPN (Manufacturer Part Number).

    Args:
        mpn: MPN to normalize
        normalized: Dictionary to store derived fields

    Returns:
        Normalized MPN (uppercase, stripped)

    Examples:
        - "abc-123" → "ABC-123"
    """
    if pd.isna(mpn) or mpn is None:
        return ""

    mpn = str(mpn).upper().strip()
    return mpn
