"""
Intelligent dish matching service for multi-dish ordering.

Provides three-tier matching:
1. Exact match - highest confidence, auto-add
2. Fuzzy match - close similarity, suggest
3. No match - insufficient similarity
"""

import re
from difflib import SequenceMatcher
from typing import Any, TypedDict
from dataclasses import dataclass


class MatchResult(TypedDict):
    """Result of a dish match attempt."""
    match_type: str  # "exact", "fuzzy", "none"
    confidence: float  # 0.0 to 1.0
    matched_dish: dict[str, Any] | None  # The menu dish if match found
    restaurant_name: str | None
    restaurant_id: str | None


@dataclass
class DishCandidate:
    """A candidate dish from a restaurant menu."""
    dish_id: str
    name: str
    restaurant_id: str
    restaurant_name: str
    price: float
    veg_type: str
    jain_friendly: bool
    allergens: list[str]


def _normalize_dish_name(name: str) -> str:
    """
    Normalize a dish name for matching.
    
    Removes punctuation, extra spaces, converts to lowercase.
    Preserves word boundaries for token matching.
    """
    if not isinstance(name, str):
        return ""
    
    # Convert to lowercase
    normalized = name.lower().strip()
    
    # Remove common punctuation but keep structure
    normalized = re.sub(r'[^\w\s-]', '', normalized)
    
    # Normalize whitespace
    normalized = re.sub(r'\s+', ' ', normalized)
    
    return normalized.strip()


def _get_tokens(name: str) -> set[str]:
    """
    Extract meaningful tokens from a dish name.
    
    Applies simple stemming for common food words.
    """
    normalized = _normalize_dish_name(name)
    tokens = set()
    
    for token in normalized.split():
        if len(token) < 2:  # Skip single-char tokens
            continue
        
        # Simple stemming for common plurals and variations
        stem = token
        
        # Plurals: remove 's' or 'es'
        if stem.endswith('ies'):
            stem = stem[:-3] + 'y'
        elif stem.endswith('es') and len(stem) > 4:
            stem = stem[:-2]
        elif stem.endswith('s') and len(stem) > 3 and not stem.endswith('ss'):
            stem = stem[:-1]
        
        tokens.add(stem)
    
    return tokens


def _calculate_similarity(requested: str, available: str) -> float:
    """
    Calculate similarity between two dish names using multiple methods.
    
    Combines:
    - Sequence matcher ratio (character-level similarity)
    - Token overlap (word-level matching)
    
    Returns score 0.0-1.0.
    """
    if not requested or not available:
        return 0.0
    
    req_norm = _normalize_dish_name(requested)
    avail_norm = _normalize_dish_name(available)
    
    if req_norm == avail_norm:
        return 1.0
    
    # Character-level similarity
    char_ratio = SequenceMatcher(None, req_norm, avail_norm).ratio()
    
    # Token-level similarity
    req_tokens = _get_tokens(requested)
    avail_tokens = _get_tokens(available)
    
    if not req_tokens or not avail_tokens:
        return char_ratio
    
    # Check if requested tokens are subset of available (e.g., "biryani" in "chicken biryani")
    if req_tokens.issubset(avail_tokens):
        # All requested words are present - this is a strong match
        # But penalize slightly if available has many extra words
        extra_words = len(avail_tokens) - len(req_tokens)
        if extra_words <= 2:  # Allow up to 2 extra words (e.g., "Hyderabadi Chicken Biryani")
            token_ratio = 0.98 - (extra_words * 0.03)  # Higher base score, smaller penalty
        else:
            token_ratio = 0.80  # Still good match even with more extra words
    else:
        # Calculate intersection ratio
        intersection = len(req_tokens & avail_tokens)
        union = len(req_tokens | avail_tokens)
        token_ratio = intersection / union if union > 0 else 0.0
    
    # Weight: 50% character similarity, 50% token matching (more balanced)
    combined = (char_ratio * 0.5) + (token_ratio * 0.5)
    
    return min(1.0, max(0.0, combined))


def match_dish_in_menu(
    requested_dish_name: str,
    menu_candidates: list[DishCandidate],
    threshold_exact: float = 0.95,
    threshold_fuzzy: float = 0.78,
) -> MatchResult:
    """
    Find the best match for a requested dish in menu candidates.
    
    Args:
        requested_dish_name: What the user asked for
        menu_candidates: List of available dishes from restaurants
        threshold_exact: Similarity for exact match classification
        threshold_fuzzy: Similarity for fuzzy match classification
    
    Returns:
        MatchResult with match_type, confidence, and matched_dish
    """
    if not requested_dish_name or not menu_candidates:
        return MatchResult(
            match_type="none",
            confidence=0.0,
            matched_dish=None,
            restaurant_name=None,
            restaurant_id=None,
        )
    
    # Find all candidates with their scores
    scored_candidates = []
    
    for candidate in menu_candidates:
        similarity = _calculate_similarity(
            requested_dish_name,
            candidate.name
        )
        scored_candidates.append((similarity, candidate))
    
    if not scored_candidates:
        return MatchResult(
            match_type="none",
            confidence=0.0,
            matched_dish=None,
            restaurant_name=None,
            restaurant_id=None,
        )
    
    # Sort by similarity (highest first)
    scored_candidates.sort(key=lambda x: x[0], reverse=True)
    best_score, best_candidate = scored_candidates[0]
    
    # Classify match type
    if best_score >= threshold_exact:
        match_type = "exact"
    elif best_score >= threshold_fuzzy:
        match_type = "fuzzy"
    else:
        match_type = "none"
    
    # Build result
    if match_type in ("exact", "fuzzy"):
        matched_dish = {
            "dish_id": best_candidate.dish_id,
            "name": best_candidate.name,
            "restaurant_id": best_candidate.restaurant_id,
            "restaurant_name": best_candidate.restaurant_name,
            "price": best_candidate.price,
            "veg_type": best_candidate.veg_type,
            "jain_friendly": best_candidate.jain_friendly,
            "allergens": best_candidate.allergens,
        }
    else:
        matched_dish = None
    
    return MatchResult(
        match_type=match_type,
        confidence=best_score,
        matched_dish=matched_dish,
        restaurant_name=best_candidate.restaurant_name if matched_dish else None,
        restaurant_id=best_candidate.restaurant_id if matched_dish else None,
    )


def find_all_matches(
    requested_dish_name: str,
    menu_candidates: list[DishCandidate],
    threshold_all: float = 0.70,  # Even lower to find all reasonable candidates
) -> list[tuple[DishCandidate, float]]:
    """
    Find ALL dishes matching a request above a threshold.
    
    Useful for showing user multiple options to choose from.
    
    Returns:
        List of (candidate, similarity_score) tuples, sorted by score descending
    """
    scored = []
    
    for candidate in menu_candidates:
        similarity = _calculate_similarity(
            requested_dish_name,
            candidate.name
        )
        
        if similarity >= threshold_all:
            scored.append((candidate, similarity))
    
    # Sort by score descending
    scored.sort(key=lambda x: x[1], reverse=True)
    
    return scored
