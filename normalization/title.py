"""
Title parsing and attribute extraction functions.

This module provides functions for extracting structured information from
product titles, including core product names, perfume concentrations, and
other attributes.
"""

import re
import pandas as pd
from typing import Dict

from .config import (
    CONCENTRATION_PATTERNS,
    SIZE_PATTERNS,
    CONCENTRATION_PATTERNS_LIST,
    SET_PATTERNS,
)


def extract_title_core_and_attributes(title: str, normalized: Dict = None) -> str:
    """
    Extract title core and attributes from title.

    Separates product name from descriptive attributes (size, color, technical specs).

    Args:
        title: Title to process
        normalized: Dictionary to store derived fields

    Returns:
        Title core (product name without attributes)
    """
    if pd.isna(title) or title is None:
        return ""

    title = str(title)

    if normalized is None:
        return title

    # Pattern to match common attribute patterns
    # Size: 50ml, 100ml, 3.4oz, etc.
    # Color: black, white, red, etc.
    # Technical specs: eau de parfum, eau de toilette, etc.

    # Extract attributes
    attributes = []

    # Size/weight patterns
    for pattern in SIZE_PATTERNS:
        matches = re.findall(pattern, title, re.IGNORECASE)
        if matches:
            attributes.extend(matches)
            title = re.sub(pattern, '', title, flags=re.IGNORECASE)

    # Perfume concentration patterns (will be extracted separately)
    for pattern in CONCENTRATION_PATTERNS_LIST:
        matches = re.findall(pattern, title, re.IGNORECASE)
        if matches:
            attributes.extend(matches)
            title = re.sub(pattern, '', title, flags=re.IGNORECASE)

    # Set/bundle patterns (will be extracted separately)
    for pattern in SET_PATTERNS:
        matches = re.findall(pattern, title, re.IGNORECASE)
        if matches:
            attributes.extend(matches)
            title = re.sub(pattern, '', title, flags=re.IGNORECASE)

    # Store extracted attributes
    if attributes:
        normalized['title_attributes'] = ', '.join(attributes)
    else:
        normalized['title_attributes'] = ""

    # Clean up title core
    title_core = re.sub(r'\s+', ' ', title).strip()
    title_core = re.sub(r'^[\W_]+|[\W_]+$', '', title_core)

    normalized['title_core'] = title_core

    return title_core


def extract_perfume_concentration(title: str, normalized: Dict = None) -> str:
    """
    Extract perfume concentration from title.

    Args:
        title: Title to process
        normalized: Dictionary to store derived fields

    Returns:
        Original title (unchanged for chaining)

    Examples:
        - "Eau de Parfum 50ml" → "edp"
        - "EDT 100ml" → "edt"
    """
    if pd.isna(title) or title is None:
        return ""

    title = str(title)

    if normalized is None:
        return title

    title_lower = title.lower()
    concentration = ""

    for pattern, code in CONCENTRATION_PATTERNS.items():
        if pattern in title_lower:
            concentration = code
            break

    normalized['perfume_concentration'] = concentration

    return title
