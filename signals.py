"""
Signal computation module for product matching system.

This module implements feature computation using a mapped function approach,
with full configurability through the signals_config module.
"""

import re
from typing import Dict, List, Tuple, Optional, Any, Set
from difflib import SequenceMatcher
import signals_config


# ============================================================================
# Signal Functions
# ============================================================================

def compute_gtin_match(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute GTIN match signal.
    
    If both products have GTINs and they match, this is a strong signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have GTINs
        
    Examples:
        - client GTIN="123", competitor GTIN="123" → (1.0, "gtin_exact", True)
        - client GTIN="123", competitor GTIN="456" → (0.0, "gtin_mismatch", True)
        - client GTIN="123", competitor GTIN="" → (0.0, "", False)
        - client GTIN="", competitor GTIN="" → (0.0, "", False)
    """
    client_gtin = client_product.get('gtin', '')
    competitor_gtin = competitor_product.get('gtin', '')
    
    # Check if both have GTINs
    present = bool(client_gtin) and bool(competitor_gtin)
    
    # If both have GTINs and they match, strong signal
    if present and client_gtin == competitor_gtin:
        return 1.0, "gtin_exact", present
    
    # If both have GTINs but don't match, no signal but present
    if present and client_gtin != competitor_gtin:
        return 0.0, "gtin_mismatch", present
    
    # If one or both don't have GTINs, no signal and not present
    return 0.0, "", present


def compute_mpn_match(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute MPN match signal.
    
    If both products have MPNs and they match, this is a strong signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have MPNs
        
    Examples:
        - client MPN="ABC-123", competitor MPN="ABC-123" → (1.0, "mpn_exact", True)
        - client MPN="ABC-123", competitor MPN="XYZ-456" → (0.0, "mpn_mismatch", True)
        - client MPN="ABC-123", competitor MPN="" → (0.0, "", False)
        - client MPN="", competitor MPN="" → (0.0, "", False)
    """
    client_mpn = client_product.get('mpn', '')
    competitor_mpn = competitor_product.get('mpn', '')
    
    # Check if both have MPNs
    present = bool(client_mpn) and bool(competitor_mpn)
    
    # If both have MPNs and they match, strong signal
    if present and client_mpn == competitor_mpn:
        return 1.0, "mpn_exact", present
    
    # If both have MPNs but don't match, no signal but present
    if present and client_mpn != competitor_mpn:
        return 0.0, "mpn_mismatch", present
    
    # If one or both don't have MPNs, no signal and not present
    return 0.0, "", present


def compute_brand_match(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute brand match signal.
    
    If both products have brands and they match, this is a strong signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have brands
        
    Examples:
        - client brand="dior", competitor brand="dior" → (1.0, "brand_exact", True)
        - client brand="dior", competitor brand="chanel" → (0.0, "brand_mismatch", True)
        - client brand="dior", competitor brand="" → (0.0, "", False)
        - client brand="", competitor brand="" → (0.0, "", False)
    """
    client_brand = client_product.get('brand', '')
    competitor_brand = competitor_product.get('brand', '')
    
    # Check if both have brands
    present = bool(client_brand) and bool(competitor_brand)
    
    # If both have brands and they match, strong signal
    if present and client_brand == competitor_brand:
        return 1.0, "brand_exact", present
    
    # If both have brands but don't match, no signal but present
    if present and client_brand != competitor_brand:
        return 0.0, "brand_mismatch", present
    
    # If one or both don't have brands, no signal and not present
    return 0.0, "", present


def compute_title_similarity(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute title similarity signal.
    
    Uses sequence matching to compute similarity between title cores.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have title_core
        
    Examples:
        - client="sauvage eau de parfum", competitor="sauvage edp" → (0.8, "title_similarity_high", True)
        - client="sauvage", competitor="sauvage" → (1.0, "title_exact", True)
        - client="sauvage", competitor="" → (0.0, "", False)
    """
    client_title = client_product.get('title_core', '')
    competitor_title = competitor_product.get('title_core', '')
    
    # Check if both have titles
    present = bool(client_title) and bool(competitor_title)
    
    # If either title is empty, no signal and not present
    if not present:
        return 0.0, "", present
    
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
    
    return similarity, reason, present


def compute_price_proximity(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute price proximity signal.
    
    Computes how close the prices are. Higher score for closer prices.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have price_normalized_usd
        
    Examples:
        - client=$100, competitor=$100 → (1.0, "price_exact", True)
        - client=$100, competitor=$110 → (0.9, "price_proximity_high", True)
        - client=$100, competitor=$0 → (0.0, "", False)
    """
    client_price = client_product.get('price_normalized_usd', 0.0)
    competitor_price = competitor_product.get('price_normalized_usd', 0.0)
    
    # Check if both have prices
    present = client_price > 0.0 and competitor_price > 0.0
    
    # If either price is zero, no signal and not present
    if not present:
        return 0.0, "", present
    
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
    
    return score, reason, present


def compute_weight_proximity(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute weight/volume proximity signal.
    
    Computes how close the weights are. Higher score for closer weights.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have net_weight_ml
        
    Examples:
        - client=50ml, competitor=50ml → (1.0, "weight_exact", True)
        - client=50ml, competitor=55ml → (0.9, "weight_proximity_high", True)
        - client=50ml, competitor=0ml → (0.0, "", False)
    """
    client_weight = client_product.get('net_weight_ml', 0.0)
    competitor_weight = competitor_product.get('net_weight_ml', 0.0)
    
    # Check if both have weights
    present = client_weight > 0.0 and competitor_weight > 0.0
    
    # If either weight is zero, no signal and not present
    if not present:
        return 0.0, "", present
    
    # Compute relative difference
    max_weight = max(client_weight, competitor_weight)
    relative_diff = abs(client_weight - competitor_weight) / max_weight
    
    # Convert difference to similarity score (closer weights = higher score)
    score = 1.0 - relative_diff
    
    # Determine reason based on score
    if score >= 0.95:
        reason = "weight_exact"
    elif score >= 0.8:
        reason = "weight_proximity_high"
    elif score >= 0.6:
        reason = "weight_proximity_medium"
    elif score >= 0.4:
        reason = "weight_proximity_low"
    else:
        reason = ""
    
    return score, reason, present


def compute_concentration_match(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute perfume concentration match signal.
    
    If both products have concentration info and they match, this is a strong signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have perfume_concentration
        
    Examples:
        - client="edp", competitor="edp" → (1.0, "concentration_exact", True)
        - client="edp", competitor="edt" → (0.0, "concentration_mismatch", True)
        - client="edp", competitor="" → (0.0, "", False)
    """
    client_concentration = client_product.get('perfume_concentration', '')
    competitor_concentration = competitor_product.get('perfume_concentration', '')
    
    # Check if both have concentration
    present = bool(client_concentration) and bool(competitor_concentration)
    
    # If both have concentration and they match, strong signal
    if present and client_concentration == competitor_concentration:
        return 1.0, "concentration_exact", present
    
    # If both have concentration but don't match, no signal but present
    if present and client_concentration != competitor_concentration:
        return 0.0, "concentration_mismatch", present
    
    # If one or both don't have concentration, no signal and not present
    return 0.0, "", present


def compute_category_similarity(
    client_product: Dict,
    competitor_product: Dict
) -> Tuple[float, str, bool]:
    """
    Compute category similarity signal.
    
    Compares category paths and computes similarity.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Tuple of (score, reason, present)
        - score: Signal score (0.0 to 1.0)
        - reason: Reason for the score
        - present: Whether both products have category_path
        
    Examples:
        - client="beauty > perfume > women", competitor="beauty > perfume > women" → (1.0, "category_exact", True)
        - client="beauty > perfume", competitor="beauty > perfume > women" → (0.7, "category_similarity", True)
        - client="beauty > perfume", competitor="" → (0.0, "", False)
    """
    client_category = client_product.get('category_path', '')
    competitor_category = competitor_product.get('category_path', '')
    
    # Check if both have categories
    present = bool(client_category) and bool(competitor_category)
    
    # If either category is empty, no signal and not present
    if not present:
        return 0.0, "", present
    
    # Split category paths into components
    client_components = [c.strip() for c in client_category.split('>')]
    competitor_components = [c.strip() for c in competitor_category.split('>')]
    
    # Compute similarity based on common components
    common_components = set(client_components) & set(competitor_components)
    total_components = set(client_components) | set(competitor_components)
    
    if not total_components:
        return 0.0, "", present
    
    similarity = len(common_components) / len(total_components)
    
    # Determine reason based on similarity score
    if similarity >= 0.95:
        reason = "category_exact"
    elif similarity >= 0.6:
        reason = "category_similarity"
    else:
        reason = ""
    
    return similarity, reason, present


# ============================================================================
# Field Mapping Dictionary
# ============================================================================

SIGNAL_FUNCTIONS = {
    'gtin': compute_gtin_match,
    'mpn': compute_mpn_match,
    'brand': compute_brand_match,
    'title_core': compute_title_similarity,
    'price_normalized_usd': compute_price_proximity,
    'net_weight_ml': compute_weight_proximity,
    'perfume_concentration': compute_concentration_match,
    'category_path': compute_category_similarity,
}


# ============================================================================
# Main Signal Computation Function
# ============================================================================

def compute_signals(
    client_product: Dict,
    competitor_product: Dict,
    signal_config: Optional[Dict[str, signals_config.SignalConfig]] = None
) -> Dict[str, Dict[str, Any]]:
    """
    Compute all signals for a product pair.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        signal_config: Optional configuration for signals
            {
                'gtin': SignalConfig(weight=0.5, allow_null=True, top_priority=True, enabled=True),
                'brand': SignalConfig(weight=0.15, allow_null=True, top_priority=False, enabled=True),
                ...
            }
        
    Returns:
        Dictionary with signal scores, reasons, and present flags
        {
            'gtin': {'score': 1.0, 'reason': 'gtin_exact', 'present': True},
            'brand': {'score': 1.0, 'reason': 'brand_exact', 'present': True},
            ...
        }
    """
    if signal_config is None:
        signal_config = signals_config.get_default_signal_config()
    
    signals = {}
    
    # Get enabled signals
    enabled_signals = signals_config.get_enabled_signals(signal_config)
    
    # Compute each signal
    for field in enabled_signals:
        if field not in SIGNAL_FUNCTIONS:
            continue
        
        signal_func = SIGNAL_FUNCTIONS[field]
        config = signal_config[field]
        
        # Compute signal (now returns score, reason, present)
        score, reason, present = signal_func(client_product, competitor_product)
        
        signals[field] = {
            'score': score,
            'reason': reason,
            'present': present,
        }
    
    return signals


def compute_signals_with_config(
    client_product: Dict,
    competitor_product: Dict,
    signal_config: Optional[Dict[str, signals_config.SignalConfig]] = None
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, signals_config.SignalConfig], List[str], Set[str]]:
    """
    Compute signals and return configuration, priority signals, and signals for normalization.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        signal_config: Optional configuration for signals
        
    Returns:
        Tuple of (signals, config, priority_signals, signals_for_normalization)
        - signals: Dictionary of signal scores, reasons, and present flags
        - config: Signal configuration
        - priority_signals: List of top priority signal fields
        - signals_for_normalization: Set of signal fields to include in weight normalization
    """
    # Select configuration based on data availability
    if signal_config is None:
        signal_config = signals_config.select_signal_config(client_product, competitor_product)
    
    # Compute signals
    signals = compute_signals(client_product, competitor_product, signal_config)
    
    # Get priority signals
    priority_signals = [
        field for field, config in signal_config.items()
        if config.top_priority and config.enabled
    ]
    
    # Determine which signals should be included in normalization
    # If allow_null=True and field is not present (present=False), exclude from normalization
    signals_for_normalization = set()
    for field, config in signal_config.items():
        if not config.enabled:
            continue
        
        # If allow_null=True and field is not present, exclude from normalization
        if config.allow_null and not signals.get(field, {}).get('present', False):
            continue
        
        # Otherwise, include in normalization
        signals_for_normalization.add(field)
    
    return signals, signal_config, priority_signals, signals_for_normalization


def compute_signals_batch(
    client_products: List[Dict],
    competitor_products: List[Dict],
    signal_config: Optional[Dict[str, signals_config.SignalConfig]] = None
) -> List[Tuple[Dict, Dict, Dict[str, Dict[str, Any]]]]:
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
            signals = compute_signals(client_product, competitor_product, signal_config)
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


def get_default_signal_config() -> Dict[str, signals_config.SignalConfig]:
    """
    Get the default signal configuration.
    
    Returns:
        Default configuration dictionary
    """
    return signals_config.get_default_signal_config()


def get_no_gtin_signal_config() -> Dict[str, signals_config.SignalConfig]:
    """
    Get the signal configuration for products without GTIN.
    
    Returns:
        Configuration dictionary for non-GTIN matching
    """
    return signals_config.get_no_gtin_signal_config()
