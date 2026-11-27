"""Personal-finance planning calculators: compound growth, loans, rule of 72."""

import math
from typing import Dict, List, Union

from .utils import validate_number


def compound_growth(
    principal: float,
    annual_rate: float,
    years: int,
    monthly_contribution: float = 0.0,
    compounds_per_year: int = 12,
) -> Dict[str, Union[float, List[float]]]:
    """Project savings growth with compound interest and monthly deposits.

    Simulates month by month. Interest compounds ``compounds_per_year`` times
    per year (converted to an equivalent monthly rate), and each
    ``monthly_contribution`` is deposited at the end of the month.

    Args:
        principal: Starting balance (>= 0).
        annual_rate: Nominal annual interest rate as a decimal (e.g., 0.07).
            Negative rates are allowed (must be > -1).
        years: Number of whole years to project (>= 1).
        monthly_contribution: Amount deposited at the end of every month (>= 0).
        compounds_per_year: Compounding periods per year (>= 1). Defaults to 12.

    Returns:
        Dictionary with:
            - final_balance (float): Balance after ``years`` years.
            - total_contributed (float): principal + all monthly deposits.
            - total_interest (float): final_balance - total_contributed.
            - yearly_balances (list[float]): Balance at the end of each year.

    Raises:
        TypeError: If inputs have the wrong type.
        ValueError: If inputs are out of range.

    Example:
        >>> result = compound_growth(1000, 0.07, 10, monthly_contribution=100)
        >>> round(result["final_balance"], 2)
        19318.14
    """
    p = validate_number(principal, "principal", non_negative=True)
    rate = validate_number(annual_rate, "annual_rate")
    if rate <= -1.0:
        raise ValueError(f"annual_rate must be greater than -1, got {rate}")
    contrib = validate_number(monthly_contribution, "monthly_contribution", non_negative=True)
    for name, val in (("years", years), ("compounds_per_year", compounds_per_year)):
        if isinstance(val, bool) or not isinstance(val, int):
            raise TypeError(f"{name} must be an int, got {type(val).__name__}")
        if val < 1:
            raise ValueError(f"{name} must be at least 1, got {val}")

    periodic = rate / compounds_per_year
    if periodic <= -1.0:
        raise ValueError("annual_rate / compounds_per_year must be greater than -1")
    monthly_rate = (1.0 + periodic) ** (compounds_per_year / 12.0) - 1.0

    balance = p
    yearly: List[float] = []
    try:
        for _ in range(years):
            for _ in range(12):
                balance = balance * (1.0 + monthly_rate) + contrib
            if math.isinf(balance):
                raise OverflowError
            yearly.append(balance)
    except OverflowError:
        raise ValueError("projection overflowed; inputs are too large") from None

    total_contributed = p + contrib * 12 * years
    return {
        "final_balance": balance,
        "total_contributed": total_contributed,
        "total_interest": balance - total_contributed,
        "yearly_balances": yearly,
    }


def loan_payment(principal: float, annual_rate: float, years: float) -> Dict[str, float]:
    """Calculate the fixed monthly payment on an amortizing loan.

    Uses the standard amortization formula
    ``P * i / (1 - (1 + i) ** -n)`` where ``i`` is the monthly rate and
    ``n`` the number of monthly payments. A 0% loan is just ``P / n``.

    Args:
        principal: Amount borrowed (> 0).
        annual_rate: Annual interest rate (APR) as a decimal (>= 0).
        years: Loan term in years (> 0). Rounded to the nearest whole month.

    Returns:
        Dictionary with:
            - monthly_payment (float)
            - num_payments (int)
            - total_paid (float)
            - total_interest (float)

    Raises:
        TypeError: If inputs are non-numeric.
        ValueError: If inputs are out of range or the term is under one month.

    Example:
        >>> round(loan_payment(20000, 0.06, 5)["monthly_payment"], 2)
        386.66
    """
    p = validate_number(principal, "principal", positive=True)
    rate = validate_number(annual_rate, "annual_rate", non_negative=True)
    y = validate_number(years, "years", positive=True)
    n = int(round(y * 12))
    if n < 1:
        raise ValueError("loan term must be at least one month")

    i = rate / 12.0
    if i == 0.0:
        payment = p / n
    else:
        try:
            payment = p * i / (1.0 - (1.0 + i) ** -n)
        except OverflowError:
            raise ValueError("inputs are too large to compute a payment") from None
    total = payment * n
    return {
        "monthly_payment": payment,
        "num_payments": n,
        "total_paid": total,
        "total_interest": total - p,
    }


def rule_of_72(annual_rate: float) -> Dict[str, float]:
    """Estimate how many years it takes money to double.

    The rule of 72 is the classic mental-math shortcut: divide 72 by the
    interest rate in percent. This function returns both the shortcut and the
    exact answer, ``ln(2) / ln(1 + rate)``, so students can see how close it is.

    Args:
        annual_rate: Annual growth rate as a decimal (> 0), e.g., 0.08 for 8%.

    Returns:
        Dictionary with:
            - estimate_years (float): ``72 / (rate * 100)``.
            - exact_years (float): Exact doubling time with annual compounding.

    Raises:
        TypeError: If annual_rate is non-numeric.
        ValueError: If annual_rate is not positive.

    Example:
        >>> rule_of_72(0.08)
        {'estimate_years': 9.0, 'exact_years': 9.0064...}
    """
    rate = validate_number(annual_rate, "annual_rate", positive=True)
    return {
        "estimate_years": 72.0 / (rate * 100.0),
        "exact_years": math.log(2.0) / math.log1p(rate),
    }
