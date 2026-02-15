"""
Signal computation module for product matching system.

This module implements feature computation using a mapped function approach,
assigning specific weights to each field and computing similarity or relevance
signals based on normalized data.
"""

import re
from typing import Dict, List, Tuple, Optional
from difflib import SequenceMatcher


# ============================================================================
# Configuration Constants
# ============================================================================

# Signal weights configuration
# Higher weights indicate stronger signals for matching
DEFAULT_SIGNAL_WEIGHTS = {
    'gtin': 0.4,          # Strongest signal - unique identifier
    'mpn': 0.4,           # Strong signal - manufacturer identifier
    'brand': 0.3,         # Strong signal - brand must match
    'title_core': 0.2,    # Medium signal - product name similarity
    'price_normalized_usd': 0.1,  # Weak signal - prices can vary
    'category_path': 0.1,  # Weak signal - categories can vary
}

# Signal weights for products without GTIN
# When GTIN is absent, rely more on fuzzy matching signals
NO_GTIN_SIGNAL_WEIGHTS = {
    'gtin': 0.0,           # No GTIN signal available
    'mpn': 0.4,            # Still strong if available
    'brand': 0.2,          # Reduced weight - signal, not guardrail
    'title_core': 0.5,     # Increased weight - primary matching signal
    'price_normalized_usd': 0.2,  # Increased weight
    'category_path': 0.1,  # Weak signal - categories can vary
}


# ============================================================================
# Signal Functions
# ============================================================================

def compute_gtin_match(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str]:
    """
    Compute GTIN match signal.
    
    If both products have GTINs and they match, this is a strong signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason)
        
    Examples:
        - client GTIN="123", competitor GTIN="123" → (1.0, "gtin_exact")
        - client GTIN="123", competitor GTIN="" → (0.0, "")
        - client GTIN="", competitor GTIN="" → (0.0, "")
    """
    client_gtin = client_product.get('gtin', '')
    competitor_gtin = competitor_product.get('gtin', '')
    
    # If both have GTINs and they match, strong signal
    if client_gtin and competitor_gtin and client_gtin == competitor_gtin:
        return 1.0, "gtin_exact"
    
    # If both have GTINs but don't match, no signal (guardrail should catch this)
    if client_gtin and competitor_gtin and client_gtin != competitor_gtin:
        return 0.0, ""
    
    # If one or both don't have GTINs, no signal
    return 0.0, ""


def compute_mpn_match(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str]:
    """
    Compute MPN match signal.
    
    If both products have MPNs and they match, this is a strong signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason)
        
    Examples:
        - client MPN="ABC-123", competitor MPN="ABC-123" → (1.0, "mpn_exact")
        - client MPN="ABC-123", competitor MPN="" → (0.0, "")
    """
    client_mpn = client_product.get('mpn', '')
    competitor_mpn = competitor_product.get('mpn', '')
    
    # If both have MPNs and they match, strong signal
    if client_mpn and competitor_mpn and client_mpn == competitor_mpn:
        return 1.0, "mpn_exact"
    
    # If both have MPNs but don't match, no signal
    if client_mpn and competitor_mpn and client_mpn != competitor_mpn:
        return 0.0, ""
    
    # If one or both don't have MPNs, no signal
    return 0.0, ""


def compute_brand_match(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str]:
    """
    Compute brand match signal.
    
    If both products have brands and they match, this is a strong signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason)
        
    Examples:
        - client brand="dior", competitor brand="dior" → (1.0, "brand_exact")
        - client brand="dior", competitor brand="" → (0.0, "")
    """
    client_brand = client_product.get('brand', '')
    competitor_brand = competitor_product.get('brand', '')
    
    # If both have brands and they match, strong signal
    if client_brand and competitor_brand and client_brand == competitor_brand:
        return 1.0, "brand_exact"
    
    # If both have brands but don't match, no signal (guardrail should catch this)
    if client_brand and competitor_brand and client_brand != competitor_brand:
        return 0.0, ""
    
    # If one or both don't have brands, no signal
    return 0.0, ""


def compute_title_similarity(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str]:
    """
    Compute title similarity signal.
    
    Uses sequence matching to compute similarity between title cores.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason)
        
    Examples:
        - client="sauvage eau de parfum", competitor="sauvage edp" → (0.8, "title_similarity")
        - client="sauvage", competitor="sauvage" → (1.0, "title_exact")
    """
    client_title = client_product.get('title_core', '')
    competitor_title = competitor_product.get('title_core', '')
    
    # If either title is empty, no signal
    if not client_title or not competitor_title:
        return 0.0, ""
    
    # Compute similarity using sequence matcher
    similarity = SequenceMatcher(None, client_title, competitor_title).ratio()
    
    # Determine reason based on similarity score
    if similarity >= 0.95:
        reason = "title_exact"
    elif similarity >= 0.8:
        reason = "title_similarity_high"
    elif similarity >= 0.6:
        reason = "title_similarity_medium"
    elif similarity >= 0.4:
        reason = "title_similarity_low"
    else:
        reason = ""
    
    return similarity, reason


def compute_price_proximity(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str]:
    """
    Compute price proximity signal.
    
    Computes how close the prices are. Higher score for closer prices.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason)
        
    Examples:
        - client=$100, competitor=$100 → (1.0, "price_exact")
        - client=$100, competitor=$110 → (0.9, "price_proximity_high")
        - client=$100, competitor=$150 → (0.5, "price_proximity_medium")
    """
    client_price = client_product.get('price_normalized_usd', 0.0)
    competitor_price = competitor_product.get('price_normalized_usd', 0.0)
    
    # If either price is zero, no signal
    if client_price == 0.0 or competitor_price == 0.0:
        return 0.0, ""
    
    # Compute relative difference
    max_price = max(client_price, competitor_price)
    relative_diff = abs(client_price - competitor_price) / max_price
    
    # Convert difference to similarity score (closer prices = higher score)
    score = 1.0 - relative_diff
    
    # Determine reason based on score
    if score >= 0.95:
        reason = "price_exact"
    elif score >= 0.8:
        reason = "price_proximity_high"
    elif score >= 0.6:
        reason = "price_proximity_medium"
    elif score >= 0.4:
        reason = "price_proximity_low"
    else:
        reason = ""
    
    return score, reason


def compute_category_similarity(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str]:
    """
    Compute category similarity signal.
    
    Compares category paths and computes similarity.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason)
        
    Examples:
        - client="beauty > perfume > women", competitor="beauty > perfume > women" → (1.0, "category_exact")
        - client="beauty > perfume", competitor="beauty > perfume > women" → (0.7, "category_similarity")
    """
    client_category = client_product.get('category_path', '')
    competitor_category = competitor_product.get('category_path', '')
    
    # If either category is empty, no signal
    if not client_category or not competitor_category:
        return 0.0, ""
    
    # Split category paths into components
    client_components = [c.strip() for c in client_category.split('>')]
    competitor_components = [c.strip() for c in competitor_category.split('>')]
    
    # Compute similarity based on common components
    common_components = set(client_components) & set(competitor_components)
    total_components = set(client_components) | set(competitor_components)
    
    if not total_components:
        return 0.0, ""
    
    similarity = len(common_components) / len(total_components)
    
    # Determine reason based on similarity score
    if similarity >= 0.95:
        reason = "category_exact"
    elif similarity >= 0.6:
        reason = "category_similarity"
    else:
        reason = ""
    
    return similarity, reason


# ============================================================================
# Field Mapping Dictionary
# ============================================================================

SIGNAL_FUNCTIONS = {
    'gtin': compute_gtin_match,
    'mpn': compute_mpn_match,
    'brand': compute_brand_match,
    'title_core': compute_title_similarity,
    'price_normalized_usd': compute_price_proximity,
    'category_path': compute_category_similarity,
}


# ============================================================================
# Main Signal Computation Function
# ============================================================================

def compute_signals(
    client_product: Dict,
    competitor_product: Dict,
    signal_config: Optional[Dict] = None
) -> Dict:
    """
    Compute all signals for a product pair.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        signal_config: Optional configuration for signals
            {
                'weights': {'gtin': 0.4, 'brand': 0.3, ...},
                'enabled': ['gtin', 'brand', 'title_core', 'price_normalized_usd']
            }
        
    Returns:
        Dictionary with signal scores and reasons
        {
            'gtin': {'score': 1.0, 'reason': 'gtin_exact'},
            'brand': {'score': 1.0, 'reason': 'brand_exact'},
            ...
        }
    """
    if signal_config is None:
        signal_config = {
            'weights': DEFAULT_SIGNAL_WEIGHTS,
            'enabled': ['gtin', 'brand', 'title_core', 'price_normalized_usd'],
        }
    
    signals = {}
    
    # Get enabled signals
    enabled_signals = signal_config.get('enabled', list(SIGNAL_FUNCTIONS.keys()))
    
    # Compute each signal
    for field, signal_func in SIGNAL_FUNCTIONS.items():
        if field not in enabled_signals:
            continue
        
        # Compute signal
        score, reason = signal_func(client_product, competitor_product)
        
        signals[field] = {
            'score': score,
            'reason': reason,
        }
    
    return signals


def compute_signals_batch(
    client_products: List[Dict],
    competitor_products: List[Dict],
    signal_config: Optional[Dict] = None
) -> List[Tuple[Dict, Dict, Dict]]:
    """
    Compute signals for all pairs of client and competitor products.
    
    Args:
        client_products: List of normalized client products
        competitor_products: List of normalized competitor products
        signal_config: Optional configuration for signals
        
    Returns:
        List of tuples (client_product, competitor_product, signals)
    """
    results = []
    
    for client_product in client_products:
        for competitor_product in competitor_products:
            signals = compute_signals(
                client_product,
                competitor_product,
                signal_config
            )
            results.append((client_product, competitor_product, signals))
    
    return results


# ============================================================================
# Utility Functions
# ============================================================================

def get_signal_schema() -> List[str]:
    """
    Get the list of signal fields.
    
    Returns:
        List of field names
    """
    return list(SIGNAL_FUNCTIONS.keys())


def get_default_signal_config() -> Dict:
    """
    Get the default signal configuration.
    
    Returns:
        Default configuration dictionary
    """
    return {
        'weights': DEFAULT_SIGNAL_WEIGHTS,
        'enabled': ['gtin', 'brand', 'title_core', 'price_normalized_usd'],
    }


def get_no_gtin_signal_config() -> Dict:
    """
    Get the signal configuration for products without GTIN.
    
    This configuration increases weights for fuzzy matching signals
    (title similarity, price proximity) when GTIN is not available.
    
    Returns:
        Configuration dictionary for non-GTIN matching
    """
    return {
        'weights': NO_GTIN_SIGNAL_WEIGHTS,
        'enabled': ['brand', 'title_core', 'price_normalized_usd', 'category_path'],
    }


def normalize_signal_weights(weights: Dict[str, float]) -> Dict[str, float]:
    """
    Normalize signal weights to sum to 1.0.
    
    Args:
        weights: Dictionary of signal weights
        
    Returns:
        Normalized weights dictionary
    """
    total = sum(weights.values())
    if total == 0:
        return weights
    
    return {k: v / total for k, v in weights.items()}
