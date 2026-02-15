"""
Scoring module for product matching system.

This module implements a pure calculation engine that combines weighted signals
into a definitive match score. It is fully independent of signal computation
and only performs aggregation and statistical calculations.
"""

from typing import Dict, List, Tuple, Optional, Any, Set


# ============================================================================
# Scoring Configuration
# ============================================================================

DEFAULT_SCORING_CONFIG = {
    'min_confidence': 0.5,  # Minimum confidence threshold for valid matches
    'normalize_weights': True,  # Whether to normalize weights to sum to 1.0
}


# ============================================================================
# Main Scoring Function
# ============================================================================

def compute_match_score(
    guardrails_result: Tuple[bool, List[str]],
    signals_result: Dict[str, Dict[str, Any]],
    signal_weights: Dict[str, float],
    signals_for_normalization: Optional[Set[str]] = None,
    scoring_config: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Compute match score for a product pair.
    
    This is a pure calculation function that combines weighted signals into
    a confidence score. It is independent of signal computation logic.
    
    Args:
        guardrails_result: Tuple of (passed, reasons) from guardrails
        signals_result: Dictionary of signal scores and reasons
            {
                'gtin': {'score': 1.0, 'reason': 'gtin_exact'},
                'brand': {'score': 1.0, 'reason': 'brand_exact'},
                ...
            }
        signal_weights: Dictionary of field -> weight
            {
                'gtin': 0.5,
                'brand': 0.15,
                ...
            }
        signals_for_normalization: Optional set of signal fields to include in weight normalization
            If provided, only these signals will be included in weight normalization
        scoring_config: Optional configuration for scoring
            {
                'min_confidence': 0.5,
                'normalize_weights': True,
            }
        
    Returns:
        Dictionary with match score and details
        {
            'confidence': 0.87,
            'match_reasons': ['brand_exact', 'title_similarity'],
            'guardrail_reasons': [],
            'signal_scores': {'gtin': 1.0, 'brand': 1.0, ...},
            'passed_guardrails': True,
            'weighted_contributions': {'gtin': 0.5, 'brand': 0.15, ...},
            'total_weight': 1.0,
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
            'weighted_contributions': {},
            'total_weight': 0.0,
        }
    
    # Filter weights to only include signals_for_normalization if provided
    if signals_for_normalization is not None:
        weights = {k: v for k, v in signal_weights.items() if k in signals_for_normalization}
    else:
        weights = signal_weights.copy()
    
    # Normalize weights if configured
    if scoring_config.get('normalize_weights', True):
        total_weight = sum(weights.values())
        if total_weight > 0:
            weights = {k: v / total_weight for k, v in weights.items()}
    
    # Compute weighted score
    confidence = 0.0
    match_reasons = []
    weighted_contributions = {}
    
    for field, weight in weights.items():
        signal_data = signals_result.get(field, {})
        score = signal_data.get('score', 0.0)
        reason = signal_data.get('reason', '')
        
        # Calculate weighted contribution
        contribution = score * weight
        weighted_contributions[field] = contribution
        confidence += contribution
        
        # Collect reasons for non-zero scores
        if score > 0 and reason:
            match_reasons.append(reason)
    
    # Remove duplicate reasons
    match_reasons = list(set(match_reasons))
    
    return {
        'confidence': confidence,
        'match_reasons': match_reasons,
        'guardrail_reasons': guardrail_reasons,
        'signal_scores': signals_result,
        'passed_guardrails': passed_guardrails,
        'weighted_contributions': weighted_contributions,
        'total_weight': sum(weights.values()),
    }


def compute_match_scores_batch(
    guardrails_results: List[Tuple[Dict, Dict, bool, List[str]]],
    signals_results: List[Tuple[Dict, Dict, Dict[str, Dict[str, Any]]]],
    signal_weights_list: List[Dict[str, float]],
    scoring_config: Optional[Dict] = None
) -> List[Dict]:
    """
    Compute match scores for all product pairs.
    
    Args:
        guardrails_results: List of tuples (client_product, competitor_product, passed, reasons)
        signals_results: List of tuples (client_product, competitor_product, signals)
        signal_weights_list: List of weight dictionaries for each pair
        scoring_config: Optional configuration for scoring
        
    Returns:
        List of match score dictionaries
    """
    # Create lookup dictionary for signals results
    signals_lookup = {}
    for client_product, competitor_product, signals in signals_results:
        key = (client_product['product_id'], competitor_product['product_id'])
        signals_lookup[key] = signals
    
    # Create lookup dictionary for weights
    weights_lookup = {}
    for i, (client_product, competitor_product, passed, reasons) in enumerate(guardrails_results):
        key = (client_product['product_id'], competitor_product['product_id'])
        if i < len(signal_weights_list):
            weights_lookup[key] = signal_weights_list[i]
    
    results = []
    
    for client_product, competitor_product, passed, reasons in guardrails_results:
        key = (client_product['product_id'], competitor_product['product_id'])
        signals = signals_lookup.get(key, {})
        weights = weights_lookup.get(key, {})
        
        guardrails_result = (passed, reasons)
        
        match_score = compute_match_score(
            guardrails_result,
            signals,
            weights,
            scoring_config
        )
        
        results.append({
            'client_product': client_product,
            'competitor_product': competitor_product,
            'match_score': match_score,
        })
    
    return results


# ============================================================================
# Advanced Scoring with Top Priority Signals
# ============================================================================

def compute_match_score_with_priority(
    guardrails_result: Tuple[bool, List[str]],
    signals_result: Dict[str, Dict[str, Any]],
    signal_weights: Dict[str, float],
    priority_signals: List[str],
    signals_for_normalization: Optional[Set[str]] = None,
    scoring_config: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Compute match score with top priority signals.
    
    If any top priority signal has a score of 1.0, return automatic match.
    
    Args:
        guardrails_result: Tuple of (passed, reasons) from guardrails
        signals_result: Dictionary of signal scores and reasons
        signal_weights: Dictionary of field -> weight
        priority_signals: List of signal fields that are top priority
        signals_for_normalization: Optional set of signal fields to include in weight normalization
        scoring_config: Optional configuration for scoring
        
    Returns:
        Dictionary with match score and details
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
            'weighted_contributions': {},
            'total_weight': 0.0,
            'priority_match': False,
        }
    
    # Check if any priority signal has perfect match
    priority_match = False
    priority_reasons = []
    
    for priority_field in priority_signals:
        signal_data = signals_result.get(priority_field, {})
        score = signal_data.get('score', 0.0)
        reason = signal_data.get('reason', '')
        
        if score >= 1.0:
            priority_match = True
            if reason:
                priority_reasons.append(reason)
    
    # If priority match found, return automatic high confidence
    if priority_match:
        return {
            'confidence': 1.0,
            'match_reasons': priority_reasons,
            'guardrail_reasons': guardrail_reasons,
            'signal_scores': signals_result,
            'passed_guardrails': True,
            'weighted_contributions': {},
            'total_weight': 0.0,
            'priority_match': True,
        }
    
    # Otherwise, compute normal score
    return compute_match_score(
        guardrails_result,
        signals_result,
        signal_weights,
        signals_for_normalization,
        scoring_config
    )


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
        'passed_guardrails': match_score['passed_guardrails'],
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


def get_match_statistics(matches: List[Dict]) -> Dict[str, Any]:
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
            'priority_matches': 0,
        }
    
    confidences = [match['match_score']['confidence'] for match in matches]
    
    high_confidence = sum(1 for c in confidences if c >= 0.8)
    medium_confidence = sum(1 for c in confidences if 0.5 <= c < 0.8)
    low_confidence = sum(1 for c in confidences if c < 0.5)
    priority_matches = sum(
        1 for match in matches
        if match['match_score'].get('priority_match', False)
    )
    
    return {
        'total_matches': len(matches),
        'high_confidence_matches': high_confidence,
        'medium_confidence_matches': medium_confidence,
        'low_confidence_matches': low_confidence,
        'average_confidence': sum(confidences) / len(confidences),
        'priority_matches': priority_matches,
    }
