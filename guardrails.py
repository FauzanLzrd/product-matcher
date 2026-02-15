"""
Guardrail validation module for product matching system.

This module implements a validation system using a mapped function architecture
similar to normalization, where each field has corresponding guardrail functions
to enforce data quality constraints and filter invalid candidates.
"""

import pandas as pd
from typing import Dict, List, Tuple, Optional


# ============================================================================
# Configuration Constants
# ============================================================================

# Default guardrail configuration
DEFAULT_GUARDRAIL_CONFIG = {
    'tolerance': {
        'net_weight_ml': 0.1,      # 10% tolerance for weight/volume
        'price_normalized_usd': 0.5,  # 50% tolerance for price
        'title_core': 0.3,         # 30% minimum title similarity
    },
    'enabled': [
        'gtin',
        'brand',
        'perfume_concentration',
        'net_weight_ml',
        'is_set',
        'title_core',  # Added for non-GTIN matching
    ],
}


# ============================================================================
# Guardrail Functions
# ============================================================================

def check_gtin_mismatch(
    client_product: Dict,
    competitor_product: Dict,
    tolerance: float = 0.0
) -> Tuple[bool, str]:
    """
    Check for GTIN mismatch between client and competitor products.
    
    If both products have GTINs and they don't match, this is a hard rejection.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        tolerance: Not used for GTIN (exact match required)
        
    Returns:
        Tuple of (passed, reason)
        
    Examples:
        - client GTIN="123", competitor GTIN="123" → (True, "")
        - client GTIN="123", competitor GTIN="456" → (False, "gtin_mismatch")
    """
    client_gtin = client_product.get('gtin', '')
    competitor_gtin = competitor_product.get('gtin', '')
    
    # If both have GTINs, they must match
    if client_gtin and competitor_gtin:
        if client_gtin != competitor_gtin:
            return False, "gtin_mismatch"
    
    return True, ""


def check_brand_mismatch(
    client_product: Dict,
    competitor_product: Dict,
    tolerance: float = 0.0
) -> Tuple[bool, str]:
    """
    Check for brand mismatch between client and competitor products.
    
    If both products have GTINs and they match, brands must also match.
    If GTINs are absent or don't match, brand guardrail is disabled to allow
    fuzzy matching based on title similarity and other signals.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        tolerance: Not used for brand (exact match required)
        
    Returns:
        Tuple of (passed, reason)
        
    Examples:
        - client GTIN="123", competitor GTIN="123", brands match → (True, "")
        - client GTIN="123", competitor GTIN="123", brands differ → (False, "brand_mismatch")
        - client GTIN="", competitor GTIN="" → (True, "") (guardrail disabled)
        - client GTIN="123", competitor GTIN="456" → (True, "") (guardrail disabled)
    """
    client_gtin = client_product.get('gtin', '')
    competitor_gtin = competitor_product.get('gtin', '')
    
    # Only enforce brand guardrail if GTINs are present and match
    # This allows fuzzy matching for non-GTIN products
    if client_gtin and competitor_gtin and client_gtin == competitor_gtin:
        client_brand = client_product.get('brand', '')
        competitor_brand = competitor_product.get('brand', '')
        
        # If both have brands, they must match when GTINs match
        if client_brand and competitor_brand:
            if client_brand != competitor_brand:
                return False, "brand_mismatch"
    
    # If no GTIN or GTINs don't match, don't enforce brand guardrail
    # This allows fuzzy matching based on title similarity and other signals
    return True, ""


def check_concentration_mismatch(
    client_product: Dict,
    competitor_product: Dict,
    tolerance: float = 0.0
) -> Tuple[bool, str]:
    """
    Check for perfume concentration mismatch.
    
    If both products have concentration info and they don't match, reject.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        tolerance: Not used for concentration (exact match required)
        
    Returns:
        Tuple of (passed, reason)
        
    Examples:
        - client="edp", competitor="edp" → (True, "")
        - client="edp", competitor="edt" → (False, "concentration_mismatch")
    """
    client_concentration = client_product.get('perfume_concentration', '')
    competitor_concentration = competitor_product.get('perfume_concentration', '')
    
    # If both have concentration info, they must match
    if client_concentration and competitor_concentration:
        if client_concentration != competitor_concentration:
            return False, "concentration_mismatch"
    
    return True, ""


def check_weight_mismatch(
    client_product: Dict,
    competitor_product: Dict,
    tolerance: float = 0.1
) -> Tuple[bool, str]:
    """
    Check for weight/volume mismatch.
    
    If both products have weight info, they must be within tolerance.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        tolerance: Allowed relative difference (default 10%)
        
    Returns:
        Tuple of (passed, reason)
        
    Examples:
        - client=50ml, competitor=50ml → (True, "")
        - client=50ml, competitor=55ml (10% diff) → (True, "")
        - client=50ml, competitor=60ml (20% diff) → (False, "weight_mismatch")
    """
    client_weight = client_product.get('net_weight_ml', 0.0)
    competitor_weight = competitor_product.get('net_weight_ml', 0.0)
    
    # If both have weight info, check if within tolerance
    if client_weight > 0 and competitor_weight > 0:
        relative_diff = abs(client_weight - competitor_weight) / max(client_weight, competitor_weight)
        if relative_diff > tolerance:
            return False, "weight_mismatch"
    
    return True, ""


def check_set_bundle_mismatch(
    client_product: Dict,
    competitor_product: Dict,
    tolerance: float = 0.0
) -> Tuple[bool, str]:
    """
    Check for set/bundle mismatch.
    
    If one product is a set and the other is not, reject.
    If both are sets, check if volumes match (with tolerance for sets with multiple volumes).
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        tolerance: Not used for set/bundle check
        
    Returns:
        Tuple of (passed, reason)
        
    Examples:
        - client is_set=True, competitor is_set=True → (True, "")
        - client is_set=True, competitor is_set=False → (False, "set_bundle_mismatch")
    """
    client_is_set = client_product.get('is_set', False)
    competitor_is_set = competitor_product.get('is_set', False)
    
    # If one is a set and the other is not, reject
    if client_is_set != competitor_is_set:
        return False, "set_bundle_mismatch"
    
    # If both are sets, check volumes
    if client_is_set and competitor_is_set:
        client_volumes = client_product.get('set_volumes_ml', [])
        competitor_volumes = competitor_product.get('set_volumes_ml', [])
        
        # If both have volume info, check if they match
        if client_volumes and competitor_volumes:
            # For sets with multiple volumes, check if volumes match (order-independent)
            if len(client_volumes) != len(competitor_volumes):
                return False, "set_bundle_mismatch"
            
            # Check if volumes match (with tolerance for each volume)
            for client_vol in client_volumes:
                found_match = False
                for competitor_vol in competitor_volumes:
                    if abs(client_vol - competitor_vol) < 5:  # 5ml tolerance
                        found_match = True
                        break
                if not found_match:
                    return False, "set_bundle_mismatch"
    
    return True, ""


def check_extreme_price_difference(
    client_product: Dict,
    competitor_product: Dict,
    tolerance: float = 0.5
) -> Tuple[bool, str]:
    """
    Check for extreme price difference.
    
    If the price difference is too large, reject the match.
    This can be used as a guardrail or as part of the scoring logic.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        tolerance: Allowed relative difference (default 50%)
        
    Returns:
        Tuple of (passed, reason)
        
    Examples:
        - client=$100, competitor=$100 → (True, "")
        - client=$100, competitor=$150 (50% diff) → (True, "")
        - client=$100, competitor=$200 (100% diff) → (False, "extreme_price_difference")
    """
    client_price = client_product.get('price_normalized_usd', 0.0)
    competitor_price = competitor_product.get('price_normalized_usd', 0.0)
    
    # If both have price info, check if within tolerance
    if client_price > 0 and competitor_price > 0:
        relative_diff = abs(client_price - competitor_price) / max(client_price, competitor_price)
        if relative_diff > tolerance:
            return False, "extreme_price_difference"
    
    return True, ""


def check_title_similarity_mismatch(
    client_product: Dict,
    competitor_product: Dict,
    tolerance: float = 0.3
) -> Tuple[bool, str]:
    """
    Check for title similarity mismatch.
    
    Reject pairs with very low title similarity. This is particularly important
    for products without GTIN, where title similarity becomes the primary
    matching signal.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        tolerance: Minimum similarity threshold (default 0.3 = 30%)
        
    Returns:
        Tuple of (passed, reason)
        
    Examples:
        - client="sauvage", competitor="sauvage" → (True, "")
        - client="sauvage", competitor="sauvage edp" → (True, "")
        - client="sauvage", competitor="flowerbomb" → (False, "title_similarity_too_low")
    """
    from difflib import SequenceMatcher
    
    client_title = client_product.get('title_core', '')
    competitor_title = competitor_product.get('title_core', '')
    
    # If both have titles, check similarity
    if client_title and competitor_title:
        similarity = SequenceMatcher(None, client_title, competitor_title).ratio()
        if similarity < tolerance:
            return False, "title_similarity_too_low"
    
    return True, ""


# ============================================================================
# Field Mapping Dictionary
# ============================================================================

GUARDRAIL_FUNCTIONS = {
    'gtin': check_gtin_mismatch,
    'brand': check_brand_mismatch,
    'perfume_concentration': check_concentration_mismatch,
    'net_weight_ml': check_weight_mismatch,
    'is_set': check_set_bundle_mismatch,
    'price_normalized_usd': check_extreme_price_difference,
    'title_core': check_title_similarity_mismatch,
}


# ============================================================================
# Main Guardrail Function
# ============================================================================

def apply_guardrails(
    client_product: Dict,
    competitor_product: Dict,
    guardrail_config: Optional[Dict] = None
) -> Tuple[bool, List[str]]:
    """
    Apply all guardrails to a product pair.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        guardrail_config: Optional configuration for guardrails
            {
                'tolerance': {
                    'net_weight_ml': 0.1,
                    'price_normalized_usd': 0.5,
                },
                'enabled': ['gtin', 'brand', 'perfume_concentration', 'net_weight_ml', 'is_set']
            }
        
    Returns:
        Tuple of (passed, reasons)
        - passed: True if all guardrails pass
        - reasons: List of reasons for failed guardrails
    """
    if guardrail_config is None:
        guardrail_config = {
            'tolerance': {
                'net_weight_ml': 0.1,
                'price_normalized_usd': 0.5,
            },
            'enabled': ['gtin', 'brand', 'perfume_concentration', 'net_weight_ml', 'is_set'],
        }
    
    passed = True
    reasons = []
    
    # Get enabled guardrails
    enabled_guardrails = guardrail_config.get('enabled', list(GUARDRAIL_FUNCTIONS.keys()))
    
    # Get tolerance configuration
    tolerance_config = guardrail_config.get('tolerance', {})
    
    # Apply each guardrail
    for field, guardrail_func in GUARDRAIL_FUNCTIONS.items():
        if field not in enabled_guardrails:
            continue
        
        # Get tolerance for this field
        tolerance = tolerance_config.get(field, 0.0)
        
        # Apply guardrail
        guardrail_passed, reason = guardrail_func(
            client_product,
            competitor_product,
            tolerance
        )
        
        if not guardrail_passed:
            passed = False
            reasons.append(reason)
    
    return passed, reasons


def apply_guardrails_batch(
    client_products: List[Dict],
    competitor_products: List[Dict],
    guardrail_config: Optional[Dict] = None
) -> List[Tuple[Dict, Dict, bool, List[str]]]:
    """
    Apply guardrails to all pairs of client and competitor products.
    
    Args:
        client_products: List of normalized client products
        competitor_products: List of normalized competitor products
        guardrail_config: Optional configuration for guardrails
        
    Returns:
        List of tuples (client_product, competitor_product, passed, reasons)
    """
    results = []
    
    for client_product in client_products:
        for competitor_product in competitor_products:
            passed, reasons = apply_guardrails(
                client_product,
                competitor_product,
                guardrail_config
            )
            results.append((client_product, competitor_product, passed, reasons))
    
    return results


# ============================================================================
# Utility Functions
# ============================================================================

def get_guardrail_schema() -> List[str]:
    """
    Get the list of guardrail fields.
    
    Returns:
        List of field names
    """
    return list(GUARDRAIL_FUNCTIONS.keys())


def get_default_guardrail_config() -> Dict:
    """
    Get the default guardrail configuration.
    
    Returns:
        Default configuration dictionary
    """
    return DEFAULT_GUARDRAIL_CONFIG.copy()
