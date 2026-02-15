"""
Utility functions for the normalization module.

This module provides helper functions and utilities for working with
normalized product data.
"""

from typing import List


def get_normalized_schema() -> List[str]:
    """
    Get the list of fields in the normalized schema.

    Returns:
        List of field names
    """
    return [
        # Original fields
        'product_id',
        'brand',
        'title',
        'gtin',
        'mpn',
        'category_path',
        'price',
        'currency',
        'attributes',
        # Derived fields
        'title_core',
        'title_attributes',
        'perfume_concentration',
        'net_weight_ml',
        'is_set',
        'set_size',
        'set_volumes_ml',
        'has_multiple_volumes',
        'price_normalized_usd',
    ]
