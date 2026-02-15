"""
Configuration constants for normalization module.

This module contains all configuration data including mappings, patterns,
and default values used throughout the normalization system.
"""

# ============================================================================
# Brand Name Normalization Mappings
# ============================================================================

# Maps various brand name variants to canonical forms
BRAND_MAPPINGS = {
    'ysl': 'yves saint laurent',
    'yves saint laurent': 'yves saint laurent',
    'saint laurent': 'yves saint laurent',
    'slp': 'saint laurent paris',
    'chanel': 'chanel',
    'dior': 'dior',
    'gucci': 'gucci',
    'prada': 'prada',
    'hermes': 'hermes',
    'versace': 'versace',
    'armani': 'armani',
    'givenchy': 'givenchy',
    'tom ford': 'tom ford',
    'creed': 'creed',
    'jo malone': 'jo malone',
    'le labo': 'le labo',
    'byredo': 'byredo',
    'maison francis kurkdjian': 'maison francis kurkdjian',
    'mfk': 'maison francis kurkdjian',
}

# ============================================================================
# Perfume Concentration Pattern Mappings
# ============================================================================

# Maps concentration terms to standardized codes
CONCENTRATION_PATTERNS = {
    'eau de parfum': 'edp',
    'edp': 'edp',
    'parfum': 'parfum',
    'eau de toilette': 'edt',
    'edt': 'edt',
    'eau de cologne': 'edc',
    'edc': 'edc',
    'eau fraiche': 'ef',
    'ef': 'ef',
    'eau de sport': 'eds',
    'eds': 'eds',
}

# ============================================================================
# Volume/Weight Extraction Patterns
# ============================================================================

# List of (pattern, unit) tuples for extracting volumes from titles
VOLUME_PATTERNS = [
    (r'(\d+(?:\.\d+)?)\s*ml', 'ml'),
    (r'(\d+(?:\.\d+)?)\s*milliliter', 'ml'),
    (r'(\d+(?:\.\d+)?)\s*oz', 'oz'),
    (r'(\d+(?:\.\d+)?)\s*ounce', 'oz'),
    (r'(\d+(?:\.\d+)?)\s*fl\.?\s*oz', 'oz'),
    (r'(\d+(?:\.\d+)?)\s*cl', 'cl'),
    (r'(\d+(?:\.\d+)?)\s*centiliter', 'cl'),
    (r'(\d+(?:\.\d+)?)\s*l', 'l'),
    (r'(\d+(?:\.\d+)?)\s*liter', 'l'),
]

# ============================================================================
# Title Attribute Extraction Patterns
# ============================================================================

# Size/weight patterns for title attribute extraction
SIZE_PATTERNS = [
    r'\b\d+(?:\.\d+)?\s*(?:ml|oz|g|kg|l|cl)\b',
    r'\b\d+(?:\.\d+)?\s*(?:milliliter|ounce|gram|kilogram|liter|centiliter)s?\b',
]

# Concentration patterns for title attribute extraction
CONCENTRATION_PATTERNS_LIST = [
    r'\b(?:eau de parfum|eau de toilette|eau de cologne|parfum|edp|edt|edc)\b',
]

# Set/bundle patterns for title attribute extraction
SET_PATTERNS = [
    r'\b(?:set|bundle|gift set|collection|kit)\b',
    r'\b\d+\s*(?:piece|pc|item|bottle)s?\s*(?:set|bundle|kit)?\b',
]

# Set/bundle indicators for detection
SET_INDICATORS = ['set', 'bundle', 'gift set', 'collection', 'kit']

# ============================================================================
# Default Values for Derived Fields
# ============================================================================

DEFAULT_DERIVED_FIELDS = {
    'title_core': '',
    'title_attributes': '',
    'perfume_concentration': '',
    'net_weight_ml': 0.0,
    'is_set': False,
    'set_size': 1,
    'set_volumes_ml': [],
    'has_multiple_volumes': False,
    'price_normalized_usd': 0.0,
}

# ============================================================================
# Currency Conversion Rates
# ============================================================================

# Currency conversion rates (to USD)
CURRENCY_RATES = {
    'USD': 1.0,
    'EUR': 1.08,
    'GBP': 1.27,
    'SEK': 0.095,
    'DKK': 0.145,
    'NOK': 0.092,
    'CHF': 1.13,
    'CAD': 0.74,
    'AUD': 0.65,
    'JPY': 0.0067,
}

# ============================================================================
# Field Mapping Dictionary
# ============================================================================

# Field mapping dictionary - maps fields to their normalization function chains
# This is defined here but imports the actual functions from their respective modules
NORMALIZATION_FUNCTIONS = {
    'brand': ['normalize_text', 'normalize_brand'],
    'title': [
        'normalize_text',
        'remove_or_extract_brand_from_title',
        'extract_title_core_and_attributes',
        'extract_perfume_concentration',
        'extract_and_normalize_weight',
        'extract_set_bundle_info',
        'extract_multiple_volumes'
    ],
    'gtin': ['normalize_text', 'normalize_gtin'],
    'mpn': ['normalize_text', 'normalize_mpn'],
    'price': ['normalize_price'],
    'currency': ['normalize_text', 'normalize_currency'],
    'category_path': ['normalize_text', 'normalize_category_path'],
}
