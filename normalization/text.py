"""
Text normalization functions.

This module provides basic text normalization operations that serve as the
foundation for all other normalization functions.
"""

import pandas as pd
from typing import Dict


def normalize_text(text: str, normalized: Dict = None) -> str:
    """
    Base text normalization function that handles lowercase and whitespace.

    This function is the foundation for all text normalization operations.
    It performs basic cleaning that should be applied to all text fields.

    Args:
        text: Text to normalize
        normalized: Dictionary to store derived fields (optional, for consistency)

    Returns:
        Normalized text (lowercase, stripped)

    Examples:
        - "  YSL  " → "ysl"
        - "YVES SAINT LAURENT" → "yves saint laurent"
    """
    if pd.isna(text) or text is None:
        return ""

    text = str(text)
    text = text.lower().strip()
    return text


def normalize_category_path(category_path: str, normalized: Dict = None) -> str:
    """
    Normalize category path.

    Args:
        category_path: Category path to normalize
        normalized: Dictionary to store derived fields

    Returns:
        Normalized category path

    Examples:
        - "Beauty > Perfume > Women" → "beauty > perfume > women"
    """
    if pd.isna(category_path) or category_path is None:
        return ""

    category_path = str(category_path).lower().strip()
    return category_path
