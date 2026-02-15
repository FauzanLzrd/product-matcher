"""
Brand normalization functions.

This module provides functions for normalizing brand names and extracting
or removing brand information from product titles.
"""

import re
import pandas as pd
from typing import Dict

from .config import BRAND_MAPPINGS


def normalize_brand(brand: str, normalized: Dict = None) -> str:
    """
    Normalize brand name to canonical form.

    Args:
        brand: Brand name to normalize
        normalized: Dictionary to store derived fields

    Returns:
        Normalized brand name

    Examples:
        - "ysl" → "yves saint laurent"
        - "dior" → "dior"
    """
    if pd.isna(brand) or brand is None:
        return ""

    brand = str(brand).lower().strip()

    return BRAND_MAPPINGS.get(brand, brand)


def remove_or_extract_brand_from_title(title: str, normalized: Dict = None) -> str:
    """
    Remove or extract brand from title.

    If brand field exists in normalized dict, remove it from title.
    If brand field doesn't exist, extract brand from title and store it.

    Args:
        title: Title to process
        normalized: Dictionary to store derived fields

    Returns:
        Title with brand removed (or original if no brand found)
    """
    if pd.isna(title) or title is None:
        return ""

    title = str(title)

    if normalized is None:
        return title

    # Check if brand already exists in normalized dict
    if 'brand' in normalized and normalized['brand']:
        # Remove brand from title
        brand = normalized['brand'].lower()
        # Remove brand variations from title
        title_lower = title.lower()

        # Try to remove brand from title
        if brand in title_lower:
            # Remove brand and clean up
            title = re.sub(re.escape(brand), '', title, flags=re.IGNORECASE)
            title = re.sub(r'\s+', ' ', title).strip()
            # Remove leading/trailing punctuation
            title = re.sub(r'^[\W_]+|[\W_]+$', '', title)
    else:
        # Try to extract brand from title
        title_lower = title.lower()
        for brand_short, brand_full in BRAND_MAPPINGS.items():
            if brand_short in title_lower:
                normalized['brand'] = brand_full
                # Remove brand from title
                title = re.sub(re.escape(brand_short), '', title, flags=re.IGNORECASE)
                title = re.sub(r'\s+', ' ', title).strip()
                title = re.sub(r'^[\W_]+|[\W_]+$', '', title)
                break

    return title
