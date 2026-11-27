"""Tests for finlearn.planning — compound growth, loans, rule of 72."""

import math
import pytest

from finlearn import compound_growth, loan_payment, rule_of_72


class TestCompoundGrowth:
    def test_matches_closed_form_with_contributions(self):
        p, r, y, c = 1000, 0.07, 10, 100
        i = r / 12
        n = y * 12
        expected = p * (1 + i) ** n + c * ((1 + i) ** n - 1) / i
        result = compound_growth(p, r, y, monthly_contribution=c)
        assert result["final_balance"] == pytest.approx(expected)

    def test_annual_compounding_no_contributions(self):
        result = compound_growth(1000, 0.05, 3, compounds_per_year=1)
        assert result["final_balance"] == pytest.approx(1000 * 1.05 ** 3)
        assert result["yearly_balances"] == pytest.approx([1050, 1102.5, 1157.625])

    def test_totals_add_up(self):
        result = compound_growth(500, 0.04, 5, monthly_contribution=50)
        assert result["total_contributed"] == pytest.approx(500 + 50 * 60)
        assert result["total_interest"] == pytest.approx(
            result["final_balance"] - result["total_contributed"]
        )
        assert len(result["yearly_balances"]) == 5
        assert result["yearly_balances"][-1] == result["final_balance"]

    def test_zero_rate(self):
        result = compound_growth(100, 0.0, 2, monthly_contribution=10)
        assert result["final_balance"] == pytest.approx(340)
        assert result["total_interest"] == pytest.approx(0)

    def test_negative_rate_shrinks(self):
        assert compound_growth(1000, -0.02, 3)["final_balance"] < 1000

    @pytest.mark.parametrize(
        "kwargs",
        [
            dict(principal=-1, annual_rate=0.05, years=1),
            dict(principal=100, annual_rate=-1.0, years=1),
            dict(principal=100, annual_rate=0.05, years=0),
            dict(principal=100, annual_rate=0.05, years=1, monthly_contribution=-5),
            dict(principal=100, annual_rate=0.05, years=1, compounds_per_year=0),
        ],
    )
    def test_out_of_range_raises(self, kwargs):
        with pytest.raises(ValueError):
            compound_growth(**kwargs)

    def test_bad_types_raise(self):
        with pytest.raises(TypeError):
            compound_growth(100, 0.05, 2.5)
        with pytest.raises(TypeError):
            compound_growth(100, 0.05, True)
        with pytest.raises(TypeError):
            compound_growth("100", 0.05, 1)

    def test_overflow_raises_valueerror(self):
        with pytest.raises(ValueError):
            compound_growth(1e300, 100.0, 50)


class TestLoanPayment:
    def test_known_car_loan(self):
        result = loan_payment(20000, 0.06, 5)
        assert result["monthly_payment"] == pytest.approx(386.656, abs=1e-3)
        assert result["num_payments"] == 60

    def test_zero_interest(self):
        result = loan_payment(1200, 0.0, 1)
        assert result["monthly_payment"] == pytest.approx(100)
        assert result["total_interest"] == pytest.approx(0)

    def test_payment_pays_off_balance(self):
        result = loan_payment(15000, 0.045, 3)
        bal = 15000.0
        for _ in range(result["num_payments"]):
            bal = bal * (1 + 0.045 / 12) - result["monthly_payment"]
        assert bal == pytest.approx(0, abs=1e-6)

    def test_totals(self):
        result = loan_payment(10000, 0.08, 4)
        assert result["total_paid"] == pytest.approx(result["monthly_payment"] * 48)
        assert result["total_interest"] == pytest.approx(result["total_paid"] - 10000)

    @pytest.mark.parametrize("args", [(0, 0.05, 1), (1000, -0.01, 1), (1000, 0.05, 0), (1000, 0.05, 0.01)])
    def test_out_of_range_raises(self, args):
        with pytest.raises(ValueError):
            loan_payment(*args)

    def test_bad_type_raises(self):
        with pytest.raises(TypeError):
            loan_payment(1000, "5%", 1)


class TestRuleOf72:
    def test_eight_percent(self):
        result = rule_of_72(0.08)
        assert result["estimate_years"] == pytest.approx(9.0)
        assert result["exact_years"] == pytest.approx(math.log(2) / math.log(1.08))

    def test_estimate_close_to_exact(self):
        for rate in (0.04, 0.06, 0.1):
            result = rule_of_72(rate)
            assert result["estimate_years"] == pytest.approx(result["exact_years"], rel=0.03)

    def test_exact_actually_doubles(self):
        y = rule_of_72(0.07)["exact_years"]
        assert 1.07 ** y == pytest.approx(2.0)

    @pytest.mark.parametrize("rate", [0, -0.05])
    def test_non_positive_raises(self, rate):
        with pytest.raises(ValueError):
            rule_of_72(rate)

    def test_bad_type_raises(self):
        with pytest.raises(TypeError):
            rule_of_72(None)
