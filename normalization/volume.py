"""
Weight and volume extraction functions.

This module provides functions for extracting and normalizing weight/volume
information from product titles, including conversion to canonical units.
"""

import re
import pandas as pd
from typing import Dict

from .config import VOLUME_PATTERNS


def extract_and_normalize_weight(title: str, normalized: Dict = None) -> str:
    """
    Extract and normalize weight/volume from title.

    Args:
        title: Title to process
        normalized: Dictionary to store derived fields

    Returns:
        Original title (unchanged for chaining)

    Examples:
        - "50ml" → 50.0 (stored in net_weight_ml)
        - "3.4oz" → 100.0 (converted to ml)
    """
    if pd.isna(title) or title is None:
        return ""

    title = str(title)

    if normalized is None:
        return title

    net_weight_ml = 0.0

    for pattern, unit in VOLUME_PATTERNS:
        match = re.search(pattern, title, re.IGNORECASE)
        if match:
            value = float(match.group(1))

            # Convert to ml (canonical unit)
            if unit == 'ml':
                net_weight_ml = value
            elif unit == 'oz':
                net_weight_ml = value * 29.5735
            elif unit == 'cl':
                net_weight_ml = value * 10
            elif unit == 'l':
                net_weight_ml = value * 1000

            break

    normalized['net_weight_ml'] = net_weight_ml

    return title


def extract_multiple_volumes(title: str, normalized: Dict = None) -> str:
    """
    Extract multiple volumes from title (for sets with different volumes).

    Args:
        title: Title to process
        normalized: Dictionary to store derived fields

    Returns:
        Original title (unchanged for chaining)

    Examples:
        - "3 piece set with 50ml, 100ml, and 200ml bottles" → set_volumes_ml=[50, 100, 200]
        - "Set 50ml" → set_volumes_ml=[50]
    """
    if pd.isna(title) or title is None:
        return ""

    title = str(title)

    if normalized is None:
        return title

    # Extract all volumes from title
    volume_pattern = r'(\d+(?:\.\d+)?)\s*(?:ml|milliliter)'
    matches = re.findall(volume_pattern, title, re.IGNORECASE)

    if matches:
        volumes = [float(m) for m in matches]
        normalized['set_volumes_ml'] = volumes
        normalized['has_multiple_volumes'] = len(volumes) > 1
    else:
        # If no volumes found in title, use net_weight_ml if available
        if 'net_weight_ml' in normalized and normalized['net_weight_ml'] > 0:
            normalized['set_volumes_ml'] = [normalized['net_weight_ml']]
            normalized['has_multiple_volumes'] = False
        else:
            normalized['set_volumes_ml'] = []
            normalized['has_multiple_volumes'] = False

    return title
