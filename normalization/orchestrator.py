"""
Main normalization orchestration functions.

This module provides the main orchestration logic that coordinates all
normalization functions to process product data.
"""

import pandas as pd
from typing import Dict

from .config import DEFAULT_DERIVED_FIELDS, NORMALIZATION_FUNCTIONS
from .text import normalize_text, normalize_category_path
from .identifiers import normalize_gtin, normalize_mpn
from .brand import normalize_brand, remove_or_extract_brand_from_title
from .financial import normalize_price, normalize_currency, normalize_price_to_usd
from .title import extract_title_core_and_attributes, extract_perfume_concentration
from .volume import extract_and_normalize_weight, extract_multiple_volumes
from .sets import extract_set_bundle_info


# Function registry for dynamic function lookup
FUNCTION_REGISTRY = {
    'normalize_text': normalize_text,
    'normalize_category_path': normalize_category_path,
    'normalize_gtin': normalize_gtin,
    'normalize_mpn': normalize_mpn,
    'normalize_brand': normalize_brand,
    'remove_or_extract_brand_from_title': remove_or_extract_brand_from_title,
    'normalize_price': normalize_price,
    'normalize_currency': normalize_currency,
    'extract_title_core_and_attributes': extract_title_core_and_attributes,
    'extract_perfume_concentration': extract_perfume_concentration,
    'extract_and_normalize_weight': extract_and_normalize_weight,
    'extract_set_bundle_info': extract_set_bundle_info,
    'extract_multiple_volumes': extract_multiple_volumes,
}


def normalize_product(product_row: pd.Series) -> Dict:
    """
    Normalize a single product row.

    Args:
        product_row: Pandas Series representing a product

    Returns:
        Dictionary with normalized product data
    """
    normalized = {}

    # Store original product_id
    if 'product_id' in product_row:
        normalized['product_id'] = product_row['product_id']

    # Apply normalization functions for each field
    for field, func_list in NORMALIZATION_FUNCTIONS.items():
        if field in product_row:
            value = product_row[field]

            # Apply each function in the chain
            for func_name in func_list:
                func = FUNCTION_REGISTRY.get(func_name)
                if func:
                    value = func(value, normalized)

            # Store final normalized value
            normalized[field] = value

    # Normalize price to USD
    if 'price' in normalized and 'currency' in normalized:
        normalized['price_normalized_usd'] = normalize_price_to_usd(
            normalized['price'],
            normalized['currency']
        )
    elif 'price' in normalized:
        normalized['price_normalized_usd'] = normalized['price']
    else:
        normalized['price_normalized_usd'] = 0.0

    # Ensure all derived fields exist
    for field, default_value in DEFAULT_DERIVED_FIELDS.items():
        if field not in normalized:
            normalized[field] = default_value

    return normalized


def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize a DataFrame of products.

    Args:
        df: DataFrame with product data

    Returns:
        DataFrame with normalized product data
    """
    normalized_rows = []

    for _, row in df.iterrows():
        normalized_row = normalize_product(row)
        normalized_rows.append(normalized_row)

    return pd.DataFrame(normalized_rows)
