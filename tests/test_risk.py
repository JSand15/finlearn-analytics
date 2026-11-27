"""Tests for finlearn.risk — Sortino, volatility, VaR, CAGR."""

import math
import pytest

from finlearn import (
    calculate_sortino_ratio,
    calculate_volatility,
    calculate_value_at_risk,
    calculate_cagr,
    calculate_sharpe_ratio,
)


class TestSortinoRatio:
    def test_known_output(self):
        r = [0.01, -0.02, 0.015, -0.005, 0.02]
        mean = sum(r) / len(r)
        dd = math.sqrt(sum(min(0.0, x) ** 2 for x in r) / len(r))
        assert calculate_sortino_ratio(r) == pytest.approx(mean / dd * math.sqrt(252))

    def test_higher_rfr_lowers_ratio(self):
        r = [0.01, -0.02, 0.015, -0.005, 0.02]
        assert calculate_sortino_ratio(r, 0.001) < calculate_sortino_ratio(r)

    def test_ignores_upside_volatility(self):
        # Bigger up-days raise Sortino; Sharpe would be dragged by the extra spread.
        calm = [0.01, -0.01, 0.01, -0.01]
        spiky = [0.05, -0.01, 0.05, -0.01]
        assert calculate_sortino_ratio(spiky) > calculate_sortino_ratio(calm)

    def test_no_downside_raises(self):
        with pytest.raises(ValueError, match="[Dd]ownside"):
            calculate_sortino_ratio([0.01, 0.02, 0.03])

    def test_too_short_raises(self):
        with pytest.raises(ValueError):
            calculate_sortino_ratio([-0.01])

    def test_bad_types_raise(self):
        with pytest.raises(TypeError):
            calculate_sortino_ratio("nope")
        with pytest.raises(TypeError):
            calculate_sortino_ratio([0.01, -0.01], risk_free_rate=True)

    def test_nan_rfr_raises(self):
        with pytest.raises(ValueError):
            calculate_sortino_ratio([0.01, -0.01], risk_free_rate=float("nan"))


class TestVolatility:
    def test_known_output(self):
        r = [0.01, -0.01, 0.02, -0.02]
        mean = sum(r) / 4
        daily = math.sqrt(sum((x - mean) ** 2 for x in r) / 3)
        assert calculate_volatility(r, annualize=False) == pytest.approx(daily)
        assert calculate_volatility(r) == pytest.approx(daily * math.sqrt(252))

    def test_constant_returns_zero(self):
        assert calculate_volatility([0.01, 0.01, 0.01]) == 0.0

    def test_consistent_with_sharpe(self):
        r = [0.002, 0.003, -0.001, 0.004, 0.0]
        mean = sum(r) / len(r)
        vol = calculate_volatility(r)
        assert calculate_sharpe_ratio(r) == pytest.approx(mean * 252 / vol)

    def test_too_short_raises(self):
        with pytest.raises(ValueError):
            calculate_volatility([0.01])

    def test_non_bool_annualize_raises(self):
        with pytest.raises(TypeError):
            calculate_volatility([0.01, 0.02], annualize=1)


class TestValueAtRisk:
    def test_known_output_interpolated(self):
        r = [0.01, -0.03, 0.02, -0.01, 0.005]
        # sorted: -0.03, -0.01, 0.005, 0.01, 0.02 ; pos = 0.2 * 4 = 0.8
        assert calculate_value_at_risk(r, 0.8) == pytest.approx(-0.03 + 0.02 * 0.8)

    def test_matches_exact_index(self):
        r = [i / 100 for i in range(-10, 11)]  # 21 points, pos = 0.05 * 20 = 1
        assert calculate_value_at_risk(r, 0.95) == pytest.approx(-0.09)

    def test_higher_confidence_more_extreme(self):
        r = [0.01, -0.03, 0.02, -0.01, 0.005, -0.02, 0.015]
        assert calculate_value_at_risk(r, 0.99) <= calculate_value_at_risk(r, 0.9)

    def test_order_independent(self):
        r = [0.01, -0.03, 0.02, -0.01]
        assert calculate_value_at_risk(r) == calculate_value_at_risk(list(reversed(r)))

    @pytest.mark.parametrize("c", [0, 1, -0.5, 1.5])
    def test_bad_confidence_raises(self, c):
        with pytest.raises(ValueError):
            calculate_value_at_risk([0.01, -0.01], c)

    def test_too_short_raises(self):
        with pytest.raises(ValueError):
            calculate_value_at_risk([0.01])


class TestCAGR:
    def test_doubling_in_ten_years(self):
        assert calculate_cagr(1000, 2000, 10) == pytest.approx(2 ** 0.1 - 1)

    def test_loss_is_negative(self):
        assert calculate_cagr(100, 50, 2) < 0

    def test_round_trip(self):
        g = calculate_cagr(250, 912.5, 7.5)
        assert 250 * (1 + g) ** 7.5 == pytest.approx(912.5)

    @pytest.mark.parametrize("args", [(0, 100, 1), (100, 0, 1), (100, 200, 0), (-1, 100, 1)])
    def test_non_positive_raises(self, args):
        with pytest.raises(ValueError):
            calculate_cagr(*args)

    def test_bad_type_raises(self):
        with pytest.raises(TypeError):
            calculate_cagr("100", 200, 1)
