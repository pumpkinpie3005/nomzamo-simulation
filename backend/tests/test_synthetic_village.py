"""Checks that the benchmark village runs and balances, and that chunking does not change its answer."""

import pytest

from backend.benchmarks.synthetic_village import SyntheticVillage


def test_a_four_hundred_house_village_runs_two_days_and_balances():
	# this exact village once crashed on a rounding error of 3.6e-15 Wh in the unsold solar
	result = SyntheticVillage(400).run(48)

	assert result.totals.sent_watt_hours.sum() > 0.0
	assert result.totals.balance_error_watt_hours() == pytest.approx(0.0, abs=1e-3)


def test_chunk_length_does_not_change_the_answer():
	whole = SyntheticVillage(60).run(72, hours_per_chunk=72)
	chunked = SyntheticVillage(60).run(72, hours_per_chunk=24)

	assert chunked.unmet_watt_hours.tolist() == pytest.approx(whole.unmet_watt_hours.tolist())
	assert chunked.totals.net_bill_rand.tolist() == pytest.approx(
		whole.totals.net_bill_rand.tolist()
	)
