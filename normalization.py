"""
Domain-specific normalization module for product matching system.

This module implements a modular mapping system where every dataset field has
a corresponding normalization function, allowing for flexible addition or removal
of cleaning methods.
"""

import re
import pandas as pd
from typing import Dict, List, Optional, Tuple


# ============================================================================
# Configuration Constants
# ============================================================================

# Brand name normalization mappings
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

# Perfume concentration pattern mappings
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

# Volume/weight extraction patterns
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

# Default values for derived fields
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
# Normalization Functions
# ============================================================================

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


def normalize_price(price: str, normalized: Dict = None) -> float:
    """
    Normalize price to float.
    
    Args:
        price: Price to normalize
        normalized: Dictionary to store derived fields (optional, for consistency)
        
    Returns:
        Normalized price as float
        
    Examples:
        - "€49.99" → 49.99
        - "1,396" → 1396.0
        - "225 SEK" → 225.0
    """
    if pd.isna(price) or price is None:
        return 0.0
    
    # Remove currency symbols and formatting
    price_str = str(price)
    price_str = re.sub(r'[^\d.,-]', '', price_str)
    
    # Handle different decimal separators
    if ',' in price_str and '.' in price_str:
        # Both separators exist - assume comma is thousands, dot is decimal
        price_str = price_str.replace(',', '')
    elif ',' in price_str:
        # Only comma - check if it's decimal or thousands separator
        # European format: 1,234.56 → 1234.56
        # European decimal: 1,23 → 1.23
        parts = price_str.split(',')
        if len(parts) == 2 and len(parts[1]) <= 2:
            # Likely decimal separator
            price_str = price_str.replace(',', '.')
        else:
            # Likely thousands separator
            price_str = price_str.replace(',', '')
    
    try:
        return float(price_str)
    except ValueError:
        return 0.0


def normalize_currency(currency: str, normalized: Dict = None) -> str:
    """
    Normalize currency code to ISO 4217 format.
    
    Args:
        currency: Currency to normalize
        normalized: Dictionary to store derived fields
        
    Returns:
        Normalized currency code (uppercase)
        
    Examples:
        - "eur" → "EUR"
        - "usd" → "USD"
        - "sek" → "SEK"
    """
    if pd.isna(currency) or currency is None:
        return ""
    
    currency = str(currency).upper().strip()
    return currency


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


# ============================================================================
# Field Mapping Dictionary
# ============================================================================

def normalize_price_to_usd(price: float, currency: str) -> float:
    """
    Convert price to USD using currency conversion rates.
    
    Args:
        price: Price in original currency
        currency: Currency code
        
    Returns:
        Price in USD
    """
    if pd.isna(price) or price is None or price == 0:
        return 0.0
    
    if pd.isna(currency) or currency is None or currency == "":
        return price  # Assume USD if no currency specified
    
    currency = currency.upper()
    rate = CURRENCY_RATES.get(currency, 1.0)
    return price * rate


# ============================================================================
# Main Normalization Function
# ============================================================================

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
            for func in func_list:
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


# ============================================================================
# Field Mapping Dictionary
# ============================================================================

# Field mapping dictionary - maps fields to their normalization function chains
NORMALIZATION_FUNCTIONS = {
    'brand': [normalize_text, normalize_brand],
    'title': [
        normalize_text,
        remove_or_extract_brand_from_title,
        extract_title_core_and_attributes,
        extract_perfume_concentration,
        extract_and_normalize_weight,
        extract_set_bundle_info,
        extract_multiple_volumes
    ],
    'gtin': [normalize_text, normalize_gtin],
    'mpn': [normalize_text, normalize_mpn],
    'price': [normalize_price],
    'currency': [normalize_text, normalize_currency],
    'category_path': [normalize_text, normalize_category_path],
}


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


# ============================================================================
# Utility Functions
# ============================================================================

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
