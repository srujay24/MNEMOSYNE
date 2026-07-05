"""
Decay engine core math (PDR §8.1–8.3).

- Recall probability: P(t) = exp(-t / λ)
- Half-life: HL = λ * ln(2)
- Online update: λ_new = λ_old + α(R - P)
  - α = learning rate
  - R = observed recall (accuracy)
  - P = predicted recall at time of interaction
"""
import numpy as np

# Default learning rate for online update
DEFAULT_ALPHA = 0.1


def recall_probability(t: float, lambda_param: float, hallucination_score: float = 0.0) -> float:
    """
    Compute recall probability at time t.

    P(t) = exp(-t / (λ * (1 - HS)))
    Higher HS shortens effective half-life (more forgetting when "hallucinating").
    """
    if lambda_param <= 0:
        return 0.0
    effective_lambda = lambda_param * (1.0 - hallucination_score)
    if effective_lambda <= 0:
        effective_lambda = lambda_param * 0.5  # fallback
    return float(np.exp(-t / effective_lambda))


def half_life_from_lambda(lambda_param: float) -> float:
    """HL = λ * ln(2)."""
    return float(lambda_param * np.log(2))


def lambda_from_half_life(half_life: float) -> float:
    """λ = HL / ln(2)."""
    if half_life <= 0:
        return 1.0  # default
    return float(half_life / np.log(2))


def online_update_lambda(
    lambda_old: float,
    predicted_recall: float,
    observed_recall: float,
    alpha: float = DEFAULT_ALPHA,
) -> float:
    """
    Online update: λ_new = λ_old + α(R - P).

    If R > P (recalled better than expected), λ increases (longer half-life).
    If R < P (recalled worse), λ decreases.
    """
    delta = alpha * (observed_recall - predicted_recall)
    lambda_new = lambda_old + delta
    return max(0.1, lambda_new)  # clamp to avoid non-positive
