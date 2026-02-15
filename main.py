"""
Main orchestration script for product matching system.

This script orchestrates the execution flow, combining the run logic to
sequentially execute normalization, guardrails, signals, and scoring.
"""

import pandas as pd
import json
from typing import Dict, List, Optional, Tuple
import random
import normalization
import guardrails
import signals
import signals_config
import scoring


# ============================================================================
# Configuration
# ============================================================================

DEFAULT_CONFIG = {
    'normalization': {
        'enabled': True,
    },
    'guardrails': {
        'enabled': True,
        'config': guardrails.get_default_guardrail_config(),
    },
    'signals': {
        'enabled': True,
        'config': signals.get_default_signal_config(),
    },
    'scoring': {
        'enabled': True,
        'config': scoring.get_default_scoring_config(),
    },
    'output': {
        'min_confidence': 0.5,
        'format': 'json',  # 'json' or 'csv'
    },
    'sampling': {
        'enabled': False,  # Enable sampling to limit client products
        'sample_size': None,  # Number of client products to process (None = all)
        'random_seed': 42,  # Random seed for reproducibility
    },
}


# ============================================================================
# Main Pipeline Functions
# ============================================================================

def load_data(client_path: str, competitor_path: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load client and competitor product data.
    
    Args:
        client_path: Path to client products CSV file
        competitor_path: Path to competitor products CSV file
        
    Returns:
        Tuple of (client_df, competitor_df)
    """
    client_df = pd.read_csv(client_path)
    competitor_df = pd.read_csv(competitor_path)
    
    return client_df, competitor_df


def run_normalization(
    client_df: pd.DataFrame,
    competitor_df: pd.DataFrame,
    config: Optional[Dict] = None
) -> Tuple[List[Dict], List[Dict]]:
    """
    Run normalization on client and competitor products.
    
    Args:
        client_df: Client products DataFrame
        competitor_df: Competitor products DataFrame
        config: Configuration dictionary
        
    Returns:
        Tuple of (client_products, competitor_products) as lists of dictionaries
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    if not config.get('normalization', {}).get('enabled', True):
        # Return raw data as dictionaries
        return client_df.to_dict('records'), competitor_df.to_dict('records')
    
    # Normalize dataframes
    client_normalized_df = normalization.normalize_dataframe(client_df)
    competitor_normalized_df = normalization.normalize_dataframe(competitor_df)
    
    # Convert to list of dictionaries
    client_products = client_normalized_df.to_dict('records')
    competitor_products = competitor_normalized_df.to_dict('records')
    
    return client_products, competitor_products


def sample_client_products(
    client_products: List[Dict],
    config: Optional[Dict] = None
) -> List[Dict]:
    """
    Sample client products to limit the number processed.
    
    Args:
        client_products: List of client products
        config: Configuration dictionary
        
    Returns:
        Sampled list of client products
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    sampling_config = config.get('sampling', {})
    
    # If sampling is disabled or sample_size is None, return all products
    if not sampling_config.get('enabled', False):
        return client_products
    
    sample_size = sampling_config.get('sample_size')
    
    # If sample_size is None or >= total products, return all products
    if sample_size is None or sample_size >= len(client_products):
        return client_products
    
    # Set random seed for reproducibility
    random_seed = sampling_config.get('random_seed', 42)
    random.seed(random_seed)
    
    # Sample client products
    sampled_products = random.sample(client_products, sample_size)
    
    print(f"Sampled {sample_size} client products from {len(client_products)} total (seed={random_seed})")
    
    return sampled_products


def run_guardrails(
    client_products: List[Dict],
    competitor_products: List[Dict],
    config: Optional[Dict] = None
) -> List[Tuple[Dict, Dict, bool, List[str]]]:
    """
    Run guardrails on all product pairs.
    
    Args:
        client_products: List of normalized client products
        competitor_products: List of normalized competitor products
        config: Configuration dictionary
        
    Returns:
        List of tuples (client_product, competitor_product, passed, reasons)
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    if not config.get('guardrails', {}).get('enabled', True):
        # Return all pairs as passed
        results = []
        for client_product in client_products:
            for competitor_product in competitor_products:
                results.append((client_product, competitor_product, True, []))
        return results
    
    guardrail_config = config.get('guardrails', {}).get('config', guardrails.get_default_guardrail_config())
    
    results = guardrails.apply_guardrails_batch(
        client_products,
        competitor_products,
        guardrail_config
    )
    
    return results


def run_signals(
    client_products: List[Dict],
    competitor_products: List[Dict],
    config: Optional[Dict] = None
) -> List[Tuple[Dict, Dict, Dict]]:
    """
    Run signal computation on all product pairs.
    
    Args:
        client_products: List of normalized client products
        competitor_products: List of normalized competitor products
        config: Configuration dictionary
        
    Returns:
        List of tuples (client_product, competitor_product, signals)
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    if not config.get('signals', {}).get('enabled', True):
        # Return empty signals for all pairs
        results = []
        for client_product in client_products:
            for competitor_product in competitor_products:
                results.append((client_product, competitor_product, {}))
        return results
    
    signal_config = config.get('signals', {}).get('config', signals.get_default_signal_config())
    
    # Compute signals with configuration for each pair
    results = []
    for client_product in client_products:
        for competitor_product in competitor_products:
            # Select configuration based on data availability
            pair_config = signals_config.select_signal_config(client_product, competitor_product)
            
            # Compute signals
            signal_data = signals.compute_signals(client_product, competitor_product, pair_config)
            
            # Get weights and priority signals
            weights = signals_config.get_signal_weights(pair_config)
            priority_signals = [
                field for field, cfg in pair_config.items()
                if cfg.top_priority and cfg.enabled
            ]
            
            results.append((client_product, competitor_product, signal_data, weights, priority_signals))
    
    return results


def run_scoring(
    guardrails_results: List[Tuple[Dict, Dict, bool, List[str]]],
    signals_results: List[Tuple[Dict, Dict, Dict, Dict, List[str]]],
    config: Optional[Dict] = None
) -> List[Dict]:
    """
    Run scoring on all product pairs.
    
    Args:
        guardrails_results: Results from guardrails
        signals_results: Results from signals (client, competitor, signals, weights, priority_signals)
        config: Configuration dictionary
        
    Returns:
        List of match dictionaries with scores
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    if not config.get('scoring', {}).get('enabled', True):
        # Return empty scores for all pairs
        results = []
        for client_product, competitor_product, passed, reasons in guardrails_results:
            results.append({
                'client_product': client_product,
                'competitor_product': competitor_product,
                'match_score': {
                    'confidence': 0.0,
                    'match_reasons': [],
                    'guardrail_reasons': reasons,
                    'signal_scores': {},
                    'passed_guardrails': passed,
                },
            })
        return results
    
    scoring_config = config.get('scoring', {}).get('config', scoring.get_default_scoring_config())
    
    # Create lookup dictionary for signals results
    signals_lookup = {}
    for client_product, competitor_product, signal_data, weights, priority_signals in signals_results:
        key = (client_product['product_id'], competitor_product['product_id'])
        signals_lookup[key] = (signal_data, weights, priority_signals)
    
    results = []
    
    for client_product, competitor_product, passed, reasons in guardrails_results:
        key = (client_product['product_id'], competitor_product['product_id'])
        signal_data, weights, priority_signals = signals_lookup.get(key, ({}, [], []))
        
        guardrails_result = (passed, reasons)
        
        # Compute score with priority handling
        match_score = scoring.compute_match_score_with_priority(
            guardrails_result,
            signal_data,
            weights,
            priority_signals,
            scoring_config
        )
        
        results.append({
            'client_product': client_product,
            'competitor_product': competitor_product,
            'match_score': match_score,
        })
    
    return results


def convert_config_to_json_serializable(config: Dict) -> Dict:
    """
    Convert configuration dictionary to JSON-serializable format.
    
    This converts SignalConfig objects to dictionaries and handles other
    non-serializable types.
    
    Args:
        config: Configuration dictionary that may contain SignalConfig objects
        
    Returns:
        JSON-serializable configuration dictionary
    """
    import copy
    
    json_config = copy.deepcopy(config)
    
    # Convert signals config if present
    if 'signals' in json_config and 'config' in json_config['signals']:
        signals_cfg = json_config['signals']['config']
        if isinstance(signals_cfg, dict):
            # Check if it contains SignalConfig objects
            if signals_cfg and isinstance(list(signals_cfg.values())[0], signals_config.SignalConfig):
                json_config['signals']['config'] = signals_config.config_to_dict(signals_cfg)
    
    # Convert guardrails config if present
    if 'guardrails' in json_config and 'config' in json_config['guardrails']:
        guardrails_cfg = json_config['guardrails']['config']
        if isinstance(guardrails_cfg, dict):
            # Guardrails config should already be JSON-serializable
            pass
    
    # Convert scoring config if present
    if 'scoring' in json_config and 'config' in json_config['scoring']:
        scoring_cfg = json_config['scoring']['config']
        if isinstance(scoring_cfg, dict):
            # Scoring config should already be JSON-serializable
            pass
    
    return json_config


def run_pipeline(
    client_path: str,
    competitor_path: str,
    config: Optional[Dict] = None
) -> Dict:
    """
    Run the complete product matching pipeline with memory optimization.
    
    This version applies guardrails before signals processing to reduce memory usage.
    Only pairs that pass guardrails have signals computed and scored.
    
    Args:
        client_path: Path to client products CSV file
        competitor_path: Path to competitor products CSV file
        config: Configuration dictionary
        
    Returns:
        Dictionary with pipeline results
        {
            'matches': [...],
            'statistics': {...},
            'config': {...}
        }
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    print("Loading data...")
    client_df, competitor_df = load_data(client_path, competitor_path)
    print(f"Loaded {len(client_df)} client products and {len(competitor_df)} competitor products")
    
    print("\nRunning normalization...")
    client_products, competitor_products = run_normalization(
        client_df,
        competitor_df,
        config
    )
    print(f"Normalized {len(client_products)} client products and {len(competitor_products)} competitor products")
    
    print("\nApplying sampling to client products...")
    client_products = sample_client_products(client_products, config)
    print(f"Processing {len(client_products)} client products")
    
    print("\nRunning guardrails...")
    guardrails_results = run_guardrails(
        client_products,
        competitor_products,
        config
    )
    passed_guardrails = sum(1 for _, _, passed, _ in guardrails_results if passed)
    print(f"Guardrails: {passed_guardrails}/{len(guardrails_results)} pairs passed")
    
    # Filter to only pairs that passed guardrails
    passed_guardrails_results = [
        (client_product, competitor_product, passed, reasons)
        for client_product, competitor_product, passed, reasons in guardrails_results
        if passed
    ]
    
    print(f"\nRunning signals and scoring on {len(passed_guardrails_results)} pairs that passed guardrails...")
    
    # Process signals and scoring in a memory-efficient way
    # Only compute signals for pairs that passed guardrails
    matches = []
    scoring_config = config.get('scoring', {}).get('config', scoring.get_default_scoring_config())
    
    for client_product, competitor_product, passed, reasons in passed_guardrails_results:
        # Compute signals with configuration
        signal_data, pair_config, priority_signals, signals_for_normalization = signals.compute_signals_with_config(
            client_product,
            competitor_product
        )
        
        # Get weights
        weights = signals_config.get_signal_weights(pair_config)
        
        # Compute score with priority handling and signals_for_normalization
        guardrails_result = (passed, reasons)
        match_score = scoring.compute_match_score_with_priority(
            guardrails_result,
            signal_data,
            weights,
            priority_signals,
            signals_for_normalization,
            scoring_config
        )
        
        matches.append({
            'client_product': client_product,
            'competitor_product': competitor_product,
            'match_score': match_score,
        })
    
    print(f"Computed scores for {len(matches)} pairs")
    
    # Filter matches by confidence
    min_confidence = config.get('output', {}).get('min_confidence', 0.5)
    filtered_matches = scoring.filter_matches_by_confidence(matches, min_confidence)
    print(f"Filtered to {len(filtered_matches)} matches with confidence >= {min_confidence}")
    
    # Sort matches by confidence in descending order
    filtered_matches.sort(key=lambda x: x['match_score']['confidence'], reverse=True)
    print(f"Sorted matches by confidence (descending)")
    
    # Get statistics
    statistics = scoring.get_match_statistics(filtered_matches)
    
    # Format output
    output_format = config.get('output', {}).get('format', 'json')
    if output_format == 'json':
        formatted_matches = scoring.format_matches_output(filtered_matches)
    else:
        formatted_matches = filtered_matches
    
    # Convert config to JSON-serializable format
    json_config = convert_config_to_json_serializable(config)
    
    return {
        'matches': formatted_matches,
        'statistics': statistics,
        'config': json_config,
    }


# ============================================================================
# Output Functions
# ============================================================================

def save_results(results: Dict, output_path: str) -> None:
    """
    Save results to file.
    
    Args:
        results: Results dictionary from run_pipeline
        output_path: Path to output file
    """
    output_format = results['config'].get('output', {}).get('format', 'json')
    
    if output_format == 'json':
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
    elif output_format == 'csv':
        # Convert matches to DataFrame
        matches_df = pd.DataFrame(results['matches'])
        matches_df.to_csv(output_path, index=False)
    else:
        raise ValueError(f"Unsupported output format: {output_format}")
    
    print(f"\nResults saved to {output_path}")


def print_summary(results: Dict) -> None:
    """
    Print summary of results.
    
    Args:
        results: Results dictionary from run_pipeline
    """
    print("\n" + "="*50)
    print("MATCHING RESULTS SUMMARY")
    print("="*50)
    
    stats = results['statistics']
    print(f"Total matches: {stats['total_matches']}")
    print(f"High confidence (>= 0.8): {stats['high_confidence_matches']}")
    print(f"Medium confidence (0.5 - 0.8): {stats['medium_confidence_matches']}")
    print(f"Low confidence (< 0.5): {stats['low_confidence_matches']}")
    print(f"Average confidence: {stats['average_confidence']:.2f}")
    
    print("\n" + "="*50)
    print("TOP 5 MATCHES")
    print("="*50)
    
    # Sort by confidence and get top 5
    matches = results['matches']
    if isinstance(matches[0], dict) and 'match_confidence' in matches[0]:
        # Already formatted
        sorted_matches = sorted(matches, key=lambda x: x['match_confidence'], reverse=True)[:5]
    else:
        # Need to format
        sorted_matches = sorted(matches, key=lambda x: x['match_score']['confidence'], reverse=True)[:5]
        sorted_matches = [scoring.format_match_output(m) for m in sorted_matches]
    
    for i, match in enumerate(sorted_matches, 1):
        print(f"\n{i}. Confidence: {match['match_confidence']}")
        print(f"   Client: {match['client_product']['brand']} - {match['client_product']['title']}")
        print(f"   Competitor: {match['competitor_product']['brand']} - {match['competitor_product']['title']}")
        print(f"   Reasons: {', '.join(match['match_reasons'])}")


# ============================================================================
# Main Entry Point
# ============================================================================

def main(
    client_path: str,
    competitor_path: str,
    output_path: Optional[str] = None,
    config: Optional[Dict] = None
) -> None:
    """
    Main entry point for the product matching pipeline.
    
    Args:
        client_path: Path to client products CSV file
        competitor_path: Path to competitor products CSV file
        output_path: Optional path to output file
        config: Optional configuration dictionary
    """
    if config is None:
        config = DEFAULT_CONFIG
    
    # Run pipeline
    results = run_pipeline(client_path, competitor_path, config)
    
    # Print summary
    print_summary(results)
    
    # Save results if output path provided
    if output_path:
        save_results(results, output_path)
    
    return results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Product Matching Pipeline')
    parser.add_argument(
        '--client',
        required=True,
        help='Path to client products CSV file'
    )
    parser.add_argument(
        '--competitor',
        required=True,
        help='Path to competitor products CSV file'
    )
    parser.add_argument(
        '--output',
        help='Path to output file (optional)'
    )
    parser.add_argument(
        '--min-confidence',
        type=float,
        default=0.5,
        help='Minimum confidence threshold (default: 0.5)'
    )
    parser.add_argument(
        '--format',
        choices=['json', 'csv'],
        default='json',
        help='Output format (default: json)'
    )
    parser.add_argument(
        '--sample-size',
        type=int,
        default=None,
        help='Number of client products to sample (default: all)'
    )
    parser.add_argument(
        '--sample-seed',
        type=int,
        default=42,
        help='Random seed for sampling (default: 42)'
    )
    
    args = parser.parse_args()
    
    # Update config with command line arguments
    config = DEFAULT_CONFIG.copy()
    config['output']['min_confidence'] = args.min_confidence
    config['output']['format'] = args.format
    
    # Update sampling config if sample-size is provided
    if args.sample_size is not None:
        config['sampling']['enabled'] = True
        config['sampling']['sample_size'] = args.sample_size
        config['sampling']['random_seed'] = args.sample_seed
    
    # Run pipeline
    main(
        client_path=args.client,
        competitor_path=args.competitor,
        output_path=args.output,
        config=config
    )
