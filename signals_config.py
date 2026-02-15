"""
Signals configuration module for product matching system.

This module defines the configuration for signal computation, including weights,
flags for null handling, and priority settings.
"""

from typing import Dict, Any, List, Optional


# ============================================================================
# Signal Configuration Schema
# ============================================================================

class SignalConfig:
    """
    Configuration for a single signal field.
    
    Attributes:
        weight: Numeric weight for this signal in scoring
        allow_null: If True, exclude from weight calculation if field is missing
        top_priority: If True, automatic 1.0 match when signal is present
        enabled: If False, don't compute this signal
    """
    
    def __init__(
        self,
        weight: float,
        allow_null: bool = True,
        top_priority: bool = False,
        enabled: bool = True
    ):
        self.weight = weight
        self.allow_null = allow_null
        self.top_priority = top_priority
        self.enabled = enabled
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'weight': self.weight,
            'allow_null': self.allow_null,
            'top_priority': self.top_priority,
            'enabled': self.enabled,
        }
    
    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> 'SignalConfig':
        """Create from dictionary."""
        return cls(
            weight=config.get('weight', 0.0),
            allow_null=config.get('allow_null', True),
            top_priority=config.get('top_priority', False),
            enabled=config.get('enabled', True),
        )


# ============================================================================
# Default Signal Configurations
# ============================================================================

# Single configuration for all matching scenarios
# The allow_null flag handles the difference between GTIN and non-GTIN matching
# When a field is missing and allow_null=True, it's excluded from weight normalization
DEFAULT_SIGNAL_CONFIG = {
    'gtin': SignalConfig(
        weight=1.0,
        allow_null=True,  # If missing, excluded from normalization
        top_priority=True,  # Automatic 1.0 if GTIN matches
        enabled=True
    ),
    'mpn': SignalConfig(
        weight=0.2,
        allow_null=True,  # If missing, excluded from normalization
        top_priority=True,  # Automatic 1.0 if MPN matches
        enabled=True
    ),
    'brand': SignalConfig(
        weight=0.2,
        allow_null=False,  # If missing, excluded from normalization
        top_priority=False,
        enabled=True
    ),
    'title_core': SignalConfig(
        weight=0.1,
        allow_null=False,  # Always included in normalization
        top_priority=False,
        enabled=True
    ),
    'price_normalized_usd': SignalConfig(
        weight=0.05,
        allow_null=False,  # If missing, excluded from normalization
        top_priority=False,
        enabled=True
    ),
    'net_weight_ml': SignalConfig(
        weight=0.05,
        allow_null=True,  # If missing, excluded from normalization
        top_priority=False,
        enabled=True
    ),
    'perfume_concentration': SignalConfig(
        weight=0.05,
        allow_null=False,  # Always included in normalization, even if missing
        top_priority=False,
        enabled=True
    ),
    'category_path': SignalConfig(
        weight=0.05,
        allow_null=True,  # If missing, excluded from normalization
        top_priority=False,
        enabled=True
    ),
}


# ============================================================================
# Configuration Selection
# ============================================================================

def select_signal_config(
    client_product: Dict[str, Any],
    competitor_product: Dict[str, Any]
) -> Dict[str, SignalConfig]:
    """
    Select appropriate signal configuration based on data availability.
    
    With the allow_null flag implementation, we can use a single configuration
    for all scenarios. Missing fields with allow_null=True will be excluded
    from weight normalization.
    
    Args:
        client_product: Normalized client product
        competitor_product: Normalized competitor product
        
    Returns:
        Dictionary of signal configurations for this pair
    """
    # Use single configuration for all scenarios
    # The allow_null flag handles the difference between GTIN and non-GTIN matching
    return DEFAULT_SIGNAL_CONFIG.copy()


def get_enabled_signals(config: Dict[str, SignalConfig]) -> List[str]:
    """
    Get list of enabled signal fields from configuration.
    
    Args:
        config: Signal configuration dictionary
        
    Returns:
        List of enabled signal field names
    """
    return [
        field for field, signal_config in config.items()
        if signal_config.enabled
    ]


def get_signal_weights(config: Dict[str, SignalConfig]) -> Dict[str, float]:
    """
    Extract weights from signal configuration.
    
    Args:
        config: Signal configuration dictionary
        
    Returns:
        Dictionary of field -> weight
    """
    return {
        field: signal_config.weight
        for field, signal_config in config.items()
        if signal_config.enabled
    }


def normalize_weights(config: Dict[str, SignalConfig]) -> Dict[str, float]:
    """
    Normalize signal weights to sum to 1.0.
    
    Args:
        config: Signal configuration dictionary
        
    Returns:
        Dictionary of normalized weights
    """
    weights = get_signal_weights(config)
    total = sum(weights.values())
    
    if total == 0:
        return weights
    
    return {k: v / total for k, v in weights.items()}


# ============================================================================
# Utility Functions
# ============================================================================

def config_to_dict(config: Dict[str, SignalConfig]) -> Dict[str, Dict[str, Any]]:
    """
    Convert signal configuration to dictionary format.
    
    Args:
        config: Signal configuration dictionary
        
    Returns:
        Dictionary of field -> configuration dict
    """
    return {
        field: signal_config.to_dict()
        for field, signal_config in config.items()
    }


def dict_to_config(config_dict: Dict[str, Dict[str, Any]]) -> Dict[str, SignalConfig]:
    """
    Convert dictionary to signal configuration.
    
    Args:
        config_dict: Dictionary of field -> configuration dict
        
    Returns:
        Signal configuration dictionary
    """
    return {
        field: SignalConfig.from_dict(cfg)
        for field, cfg in config_dict.items()
    }


def get_default_signal_config() -> Dict[str, SignalConfig]:
    """
    Get default signal configuration.
    
    Returns:
        Default signal configuration
    """
    return DEFAULT_SIGNAL_CONFIG.copy()
