"""
Normalization module for product matching system.

This module provides a modular mapping system where every dataset field has
a corresponding normalization function, allowing for flexible addition or removal
of cleaning methods.

The module is organized into sub-modules for better maintainability:
- config: Configuration constants, mappings, and patterns
- text: Basic text normalization functions
- identifiers: GTIN and MPN normalization
- brand: Brand-specific normalization and extraction
- financial: Price and currency normalization
- title: Title parsing and attribute extraction
- volume: Weight and volume extraction
- sets: Set and bundle detection
- orchestrator: Main normalization orchestration
- utils: Utility functions
"""

# Re-export main functions for backward compatibility and easy access
from .orchestrator import normalize_product, normalize_dataframe
from .text import normalize_text, normalize_category_path
from .identifiers import normalize_gtin, normalize_mpn
from .brand import normalize_brand, remove_or_extract_brand_from_title
from .financial import normalize_price, normalize_currency, normalize_price_to_usd
from .title import extract_title_core_and_attributes, extract_perfume_concentration
from .volume import extract_and_normalize_weight, extract_multiple_volumes
from .sets import extract_set_bundle_info
from .utils import get_normalized_schema

# Re-export configuration for advanced usage
from .config import (
    BRAND_MAPPINGS,
    CONCENTRATION_PATTERNS,
    VOLUME_PATTERNS,
    SIZE_PATTERNS,
    CONCENTRATION_PATTERNS_LIST,
    SET_PATTERNS,
    SET_INDICATORS,
    DEFAULT_DERIVED_FIELDS,
    CURRENCY_RATES,
    NORMALIZATION_FUNCTIONS,
)

__all__ = [
    # Main orchestration functions
    'normalize_product',
    'normalize_dataframe',
    # Text normalization
    'normalize_text',
    'normalize_category_path',
    # Identifier normalization
    'normalize_gtin',
    'normalize_mpn',
    # Brand normalization
    'normalize_brand',
    'remove_or_extract_brand_from_title',
    # Financial normalization
    'normalize_price',
    'normalize_currency',
    'normalize_price_to_usd',
    # Title extraction
    'extract_title_core_and_attributes',
    'extract_perfume_concentration',
    # Volume extraction
    'extract_and_normalize_weight',
    'extract_multiple_volumes',
    # Set detection
    'extract_set_bundle_info',
    # Utilities
    'get_normalized_schema',
    # Configuration
    'BRAND_MAPPINGS',
    'CONCENTRATION_PATTERNS',
    'VOLUME_PATTERNS',
    'SIZE_PATTERNS',
    'CONCENTRATION_PATTERNS_LIST',
    'SET_PATTERNS',
    'SET_INDICATORS',
    'DEFAULT_DERIVED_FIELDS',
    'CURRENCY_RATES',
    'NORMALIZATION_FUNCTIONS',
]
