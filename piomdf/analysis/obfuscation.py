"""
PIOMDF - Platform Independent Obfuscated Malware Detection Framework
Component 3: Obfuscation Analysis Layer
"""

import math
from collections import Counter
from typing import Dict, Any
import numpy as np

def shannon_entropy(byte_values: bytes) -> float:
    """Calculate the overall Shannon entropy for a byte sequence (0 to 8.0)."""
    if not byte_values:
        return 0.0
    counts = Counter(byte_values)
    total = len(byte_values)
    return -sum((c / total) * math.log2(c / total) for c in counts.values())

def determine_entropy_category(entropy: float) -> str:
    """Categorize entropy into Low, Average, or High based on PIOMDF thresholds."""
    if entropy > 7.0:
        return "High"
    elif entropy >= 6.0:
        return "Average"
    else:
        return "Low"

def sliding_window_entropy(byte_values: bytes, window_size: int = 256) -> list:
    """
    Calculate entropy over sliding windows to identify packed/encrypted regions.
    Returns a list of entropy values for each block.
    """
    entropies = []
    total_len = len(byte_values)
    if total_len == 0:
        return []
    
    for i in range(0, total_len, window_size):
        block = byte_values[i:i+window_size]
        entropies.append(shannon_entropy(block))
        
    return entropies

def analyze_pixel_density(image_array: np.ndarray) -> Dict[str, Any]:
    """
    Analyze pixel density to detect structural irregularities and uniform regions 
    often corresponding to zero-padding or encrypted sections.
    """
    # Count pixels that are strictly 0 (black/padding) or strictly 255 (white)
    zeros = np.sum(image_array == 0)
    ones = np.sum(image_array == 255)
    total_pixels = image_array.size
    
    uniform_ratio = (zeros + ones) / total_pixels if total_pixels > 0 else 0
    
    return {
        "zeros_count": int(zeros),
        "max_intensity_count": int(ones),
        "uniform_ratio": float(uniform_ratio)
    }

def analyze_obfuscation(filepath: str) -> Dict[str, Any]:
    """
    Performs full obfuscation analysis on a given binary file.
    """
    with open(filepath, "rb") as f:
        byte_values = f.read()
        
    global_entropy = shannon_entropy(byte_values)
    entropy_category = determine_entropy_category(global_entropy)
    
    # Sliding window analysis
    block_entropies = sliding_window_entropy(byte_values, window_size=256)
    high_entropy_blocks = sum(1 for e in block_entropies if e > 7.0)
    total_blocks = len(block_entropies)
    
    # Determine risk level qualitatively based on framework rules
    if entropy_category == "High" or (total_blocks > 0 and high_entropy_blocks / total_blocks > 0.5):
        risk_level = "High"
    elif entropy_category == "Average":
        risk_level = "Medium"
    else:
        risk_level = "Low"
        
    return {
        "overall_entropy": float(global_entropy),
        "entropy_category": entropy_category,
        "total_blocks": total_blocks,
        "high_entropy_blocks": high_entropy_blocks,
        "obfuscation_risk_level": risk_level
    }
