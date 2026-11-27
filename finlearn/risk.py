"""Additional risk and growth metrics: Sortino, volatility, VaR, CAGR."""

import math
from typing import List

from .utils import validate_number, validate_returns

TRADING_DAYS = 252


def calculate_sortino_ratio(
    returns: List[float],
    risk_free_rate: float = 0.0,
) -> float:
    """Calculate the annualized Sortino ratio for a series of daily returns.

    Like the Sharpe ratio, but only penalizes *downside* volatility. Returns
    above the risk-free target don't count as "risk", which matches how most
    investors actually feel about volatility.

    Downside deviation is ``sqrt(mean(min(0, r - risk_free_rate) ** 2))``
    over all observations.

    Args:
        returns: List of daily returns as decimals (e.g., 0.01 for 1%).
        risk_free_rate: Daily target / risk-free rate as a decimal. Defaults to 0.0.

    Returns:
        Annualized Sortino ratio as a float.

    Raises:
        TypeError: If inputs are non-numeric.
        ValueError: If returns has fewer than 2 values or no return falls
            below the target (downside deviation is zero).

    Example:
        >>> calculate_sortino_ratio([0.01, -0.02, 0.015, -0.005, 0.02])
        6.8873...
    """
    rfr = validate_number(risk_free_rate, "risk_free_rate")
    r = validate_returns(returns, "returns")
    if len(r) < 2:
        raise ValueError("returns must contain at least 2 values")

    n = len(r)
    mean = sum(r) / n
    try:
        downside_sq = sum(min(0.0, x - rfr) ** 2 for x in r) / n
    except OverflowError:
        raise ValueError("returns contain values too large to compute downside deviation") from None
    downside_dev = math.sqrt(downside_sq)
    if downside_dev == 0.0:
        raise ValueError(
            "Downside deviation is zero (no returns below the target); Sortino ratio is undefined"
        )
    return ((mean - rfr) / downside_dev) * math.sqrt(TRADING_DAYS)


def calculate_volatility(returns: List[float], annualize: bool = True) -> float:
    """Calculate the volatility (sample standard deviation) of daily returns.

    Args:
        returns: List of daily returns as decimals.
        annualize: If True (default), scale by ``sqrt(252)`` to get annual
            volatility. If False, return daily volatility.

    Returns:
        Volatility as a non-negative decimal (e.g., 0.18 means 18%).

    Raises:
        TypeError: If returns is not a list/tuple of numbers, or annualize is not a bool.
        ValueError: If returns has fewer than 2 values.

    Example:
        >>> calculate_volatility([0.01, -0.01, 0.02, -0.02])
        0.2898...
    """
    if not isinstance(annualize, bool):
        raise TypeError(f"annualize must be a bool, got {type(annualize).__name__}")
    r = validate_returns(returns, "returns")
    if len(r) < 2:
        raise ValueError("returns must contain at least 2 values to compute volatility")

    n = len(r)
    mean = sum(r) / n
    try:
        variance = sum((x - mean) ** 2 for x in r) / (n - 1)
    except OverflowError:
        raise ValueError("returns contain values too large to compute variance") from None
    daily = math.sqrt(variance)
    return daily * math.sqrt(TRADING_DAYS) if annualize else daily


def calculate_value_at_risk(returns: List[float], confidence: float = 0.95) -> float:
    """Calculate historical one-day Value at Risk (VaR).

    VaR answers: "On a bad day (the worst ``1 - confidence`` of days), how
    much could I lose?" It is the ``(1 - confidence)`` quantile of the
    historical returns, using linear interpolation between data points
    (the same method as ``numpy.percentile``'s default).

    The result is a return, so a loss shows up as a negative number:
    ``-0.023`` at 95% confidence means "on 5% of days, you lost 2.3% or more."

    Args:
        returns: List of daily returns as decimals.
        confidence: Confidence level strictly between 0 and 1. Defaults to 0.95.

    Returns:
        The VaR threshold return as a float.

    Raises:
        TypeError: If inputs are non-numeric.
        ValueError: If returns has fewer than 2 values or confidence is not in (0, 1).

    Example:
        >>> calculate_value_at_risk([0.01, -0.03, 0.02, -0.01, 0.005], confidence=0.8)
        -0.0140...
    """
    c = validate_number(confidence, "confidence")
    if not 0.0 < c < 1.0:
        raise ValueError(f"confidence must be between 0 and 1 (exclusive), got {c}")
    r = validate_returns(returns, "returns")
    if len(r) < 2:
        raise ValueError("returns must contain at least 2 values")

    ordered = sorted(r)
    pos = (1.0 - c) * (len(ordered) - 1)
    lower = int(math.floor(pos))
    upper = min(lower + 1, len(ordered) - 1)
    frac = pos - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * frac


def calculate_cagr(start_value: float, end_value: float, years: float) -> float:
    """Calculate the compound annual growth rate (CAGR).

    CAGR is the steady yearly growth rate that turns ``start_value`` into
    ``end_value`` over ``years`` years: ``(end / start) ** (1 / years) - 1``.

    Args:
        start_value: Starting value (must be positive).
        end_value: Ending value (must be positive).
        years: Length of the period in years (must be positive; fractions allowed).

    Returns:
        CAGR as a decimal (e.g., 0.07 means 7% per year).

    Raises:
        TypeError: If any input is non-numeric.
        ValueError: If any input is not positive.

    Example:
        >>> calculate_cagr(1000, 2000, 10)
        0.0717...
    """
    s = validate_number(start_value, "start_value", positive=True)
    e = validate_number(end_value, "end_value", positive=True)
    y = validate_number(years, "years", positive=True)
    return (e / s) ** (1.0 / y) - 1.0
