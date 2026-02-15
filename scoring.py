"""
Scoring module for product matching system.

This module implements the final aggregation logic that combines weighted signals
and guardrail results to calculate a definitive match score for entity pairs.
"""

from typing import Dict, List, Tuple, Optional
import signals


# ============================================================================
# Scoring Configuration
# ============================================================================

DEFAULT_SCORING_CONFIG = {
    'weights': signals.DEFAULT_SIGNAL_WEIGHTS,
    'guardrail_penalty': 0.0,  # Penalty for failed guardrails (0 = hard reject)
    'min_confidence': 0.5,  # Minimum confidence threshold for valid matches
}


# ============================================================================
# Main Scoring Function
# ============================================================================

def compute_match_score(
    client_product: Dict,
    competitor_product: Dict,
    guardrails_result: Tuple[bool, List[str]],
    signals_result: Dict,
    scoring_config: Optional[Dict] = None
) -> Dict:
    """
    Compute match score for a product pair.
    
    Combines weighted signals and guardrail results to calculate a definitive
    match score for entity pairs.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        guardrails_result: Tuple of (passed, reasons) from guardrails
        signals_result: Dictionary of signal scores and reasons
        scoring_config: Optional configuration for scoring
            {
                'weights': {'gtin': 0.4, 'brand': 0.3, ...},
                'guardrail_penalty': 0.0,
                'min_confidence': 0.5
            }
        
    Returns:
        Dictionary with match score and details
        {
            'confidence': 0.87,
            'match_reasons': ['brand_exact', 'title_similarity'],
            'guardrail_reasons': [],
            'signal_scores': {'gtin': 1.0, 'brand': 1.0, ...},
            'passed_guardrails': True
        }
    """
    if scoring_config is None:
        scoring_config = DEFAULT_SCORING_CONFIG
    
    # Extract guardrail results
    passed_guardrails, guardrail_reasons = guardrails_result
    
    # If guardrails failed, return low confidence
    if not passed_guardrails:
        return {
            'confidence': 0.0,
            'match_reasons': [],
            'guardrail_reasons': guardrail_reasons,
            'signal_scores': signals_result,
            'passed_guardrails': False,
        }
    
    # Get weights
    weights = scoring_config.get('weights', signals.DEFAULT_SIGNAL_WEIGHTS)
    
    # Normalize weights to sum to 1.0
    total_weight = sum(weights.values())
    if total_weight > 0:
        weights = {k: v / total_weight for k, v in weights.items()}
    
    # Compute weighted score
    confidence = 0.0
    match_reasons = []
    
    for field, signal_data in signals_result.items():
        score = signal_data.get('score', 0.0)
        reason = signal_data.get('reason', '')
        weight = weights.get(field, 0.0)
        
        # Add weighted score
        confidence += score * weight
        
        # Collect reasons for non-zero scores
        if score > 0 and reason:
            match_reasons.append(reason)
    
    # Apply guardrail penalty if configured
    guardrail_penalty = scoring_config.get('guardrail_penalty', 0.0)
    if guardrail_penalty > 0 and guardrail_reasons:
        confidence -= guardrail_penalty * len(guardrail_reasons)
        confidence = max(0.0, confidence)
    
    # Remove duplicate reasons
    match_reasons = list(set(match_reasons))
    
    return {
        'confidence': confidence,
        'match_reasons': match_reasons,
        'guardrail_reasons': guardrail_reasons,
        'signal_scores': signals_result,
        'passed_guardrails': passed_guardrails,
    }


def compute_match_scores_batch(
    guardrails_results: List[Tuple[Dict, Dict, bool, List[str]]],
    signals_results: List[Tuple[Dict, Dict, Dict]],
    scoring_config: Optional[Dict] = None
) -> List[Dict]:
    """
    Compute match scores for all product pairs.
    
    Args:
        guardrails_results: List of tuples (client_product, competitor_product, passed, reasons)
        signals_results: List of tuples (client_product, competitor_product, signals)
        scoring_config: Optional configuration for scoring
        
    Returns:
        List of match score dictionaries
    """
    # Create lookup dictionary for signals results
    signals_lookup = {}
    for client_product, competitor_product, signals in signals_results:
        key = (client_product['product_id'], competitor_product['product_id'])
        signals_lookup[key] = signals
    
    results = []
    
    for client_product, competitor_product, passed, reasons in guardrails_results:
        key = (client_product['product_id'], competitor_product['product_id'])
        signals = signals_lookup.get(key, {})
        
        guardrails_result = (passed, reasons)
        
        match_score = compute_match_score(
            client_product,
            competitor_product,
            guardrails_result,
            signals,
            scoring_config
        )
        
        results.append({
            'client_product': client_product,
            'competitor_product': competitor_product,
            'match_score': match_score,
        })
    
    return results


# ============================================================================
# Match Filtering
# ============================================================================

def filter_matches_by_confidence(
    matches: List[Dict],
    min_confidence: float = 0.5
) -> List[Dict]:
    """
    Filter matches by minimum confidence threshold.
    
    Args:
        matches: List of match dictionaries
        min_confidence: Minimum confidence threshold
        
    Returns:
        Filtered list of matches
    """
    return [
        match for match in matches
        if match['match_score']['confidence'] >= min_confidence
    ]


def get_best_match_per_client(
    matches: List[Dict]
) -> Dict[str, Dict]:
    """
    Get the best match for each client product.
    
    Args:
        matches: List of match dictionaries
        
    Returns:
        Dictionary mapping client product IDs to best matches
    """
    best_matches = {}
    
    for match in matches:
        client_id = match['client_product']['product_id']
        confidence = match['match_score']['confidence']
        
        if client_id not in best_matches:
            best_matches[client_id] = match
        else:
            if confidence > best_matches[client_id]['match_score']['confidence']:
                best_matches[client_id] = match
    
    return best_matches


# ============================================================================
# Output Formatting
# ============================================================================

def format_match_output(match: Dict) -> Dict:
    """
    Format match output for API response.
    
    Args:
        match: Match dictionary with full details
        
    Returns:
        Formatted output dictionary
    """
    client_product = match['client_product']
    competitor_product = match['competitor_product']
    match_score = match['match_score']
    
    return {
        'client_product_id': client_product.get('product_id', ''),
        'competitor_product_id': competitor_product.get('product_id', ''),
        'match_confidence': round(match_score['confidence'], 2),
        'match_reasons': match_score['match_reasons'],
        'guardrail_reasons': match_score['guardrail_reasons'],
        'client_product': {
            'brand': client_product.get('brand', ''),
            'title': client_product.get('title', ''),
            'price': client_product.get('price', 0.0),
            'currency': client_product.get('currency', ''),
        },
        'competitor_product': {
            'brand': competitor_product.get('brand', ''),
            'title': competitor_product.get('title', ''),
            'price': competitor_product.get('price', 0.0),
            'currency': competitor_product.get('currency', ''),
        },
    }


def format_matches_output(matches: List[Dict]) -> List[Dict]:
    """
    Format multiple matches for API response.
    
    Args:
        matches: List of match dictionaries
        
    Returns:
        List of formatted output dictionaries
    """
    return [format_match_output(match) for match in matches]


# ============================================================================
# Utility Functions
# ============================================================================

def get_default_scoring_config() -> Dict:
    """
    Get the default scoring configuration.
    
    Returns:
        Default configuration dictionary
    """
    return DEFAULT_SCORING_CONFIG.copy()


def get_match_statistics(matches: List[Dict]) -> Dict:
    """
    Get statistics about matches.
    
    Args:
        matches: List of match dictionaries
        
    Returns:
        Dictionary with match statistics
    """
    if not matches:
        return {
            'total_matches': 0,
            'high_confidence_matches': 0,
            'medium_confidence_matches': 0,
            'low_confidence_matches': 0,
            'average_confidence': 0.0,
        }
    
    confidences = [match['match_score']['confidence'] for match in matches]
    
    high_confidence = sum(1 for c in confidences if c >= 0.8)
    medium_confidence = sum(1 for c in confidences if 0.5 <= c < 0.8)
    low_confidence = sum(1 for c in confidences if c < 0.5)
    
    return {
        'total_matches': len(matches),
        'high_confidence_matches': high_confidence,
        'medium_confidence_matches': medium_confidence,
        'low_confidence_matches': low_confidence,
        'average_confidence': sum(confidences) / len(confidences),
    }
