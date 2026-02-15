"""
Set and bundle detection functions.

This module provides functions for detecting and extracting information about
product sets, bundles, and gift sets from product titles.
"""

import re
import pandas as pd
from typing import Dict

from .config import SET_INDICATORS


def extract_set_bundle_info(title: str, normalized: Dict = None) -> str:
    """
    Extract set/bundle information from title.

    Args:
        title: Title to process
        normalized: Dictionary to store derived fields

    Returns:
        Original title (unchanged for chaining)

    Examples:
        - "3 piece set" → is_set=True, set_size=3
        - "Gift Set" → is_set=True, set_size=1
    """
    if pd.isna(title) or title is None:
        return ""

    title = str(title)

    if normalized is None:
        return title

    is_set = False
    set_size = 1

    title_lower = title.lower()

    # Check for set/bundle indicators
    for indicator in SET_INDICATORS:
        if indicator in title_lower:
            is_set = True
            break

    # Extract set size
    set_size_pattern = r'(\d+)\s*(?:piece|pc|item|bottle)s?\s*(?:set|bundle|kit)?'
    match = re.search(set_size_pattern, title, re.IGNORECASE)
    if match:
        set_size = int(match.group(1))

    normalized['is_set'] = is_set
    normalized['set_size'] = set_size

    return title
