"""
Hallucination engine (FR-4, PDR §8.4).

Rule-based: confidence proxy (response time, attempts) vs truth proxy (correctness).
Output: Hallucination Score (HS) in [0, 1]. Higher = more "false confidence".
"""
from typing import Optional


def compute_hallucination_score(
    accuracy: float,
    response_time: Optional[float] = None,
    attempts: int = 1,
) -> float:
    """
    Compute hallucination score from interaction signals.

    - Low accuracy + fast response = high HS (guessed quickly, wrong)
    - Low accuracy + many attempts = high HS (trial and error, not genuine recall)
    - High accuracy + reasonable time = low HS
    """
    hs = 0.0

    # 1. Accuracy penalty: low accuracy suggests false confidence
    if accuracy < 0.5:
        hs += 0.4 * (1 - accuracy)  # up to 0.2
    elif accuracy < 0.8:
        hs += 0.1

    # 2. Attempts penalty: many attempts before correct = weak recall
    if attempts > 1:
        hs += min(0.4, 0.2 * (attempts - 1))  # +0.2 per extra attempt, cap 0.4

    # 3. Response time pattern (if available)
    # Very fast + wrong = guessing; very slow + wrong = confused
    if response_time is not None:
        # Arbitrary: < 2s and wrong = fast guess
        if response_time < 2.0 and accuracy < 0.7:
            hs += 0.2
        # Very long + wrong = struggling/confused (some hallucination)
        elif response_time > 30.0 and accuracy < 0.7:
            hs += 0.1

    return min(1.0, hs)
