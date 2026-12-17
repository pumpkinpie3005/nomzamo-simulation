"""Checks the ideal controller programme against hand calculations (reference battery: 100 Wh, 20 Wh minimum, 90% each way)."""

import numpy as np
import pytest

from backend.app.engine.ideal_controller_program import IdealControllerProgram
from backend.tests.reference_equipment import reference_battery


def solve(pv, demand, efficiency=0.81, rated=500.0, caps=None):
	# the battery limits come from the reference battery, one per house
	houses = np.asarray(pv).shape[1]
	limits = reference_battery(capacity_watt_hours=[100.0] * houses).operating_limits()
	program = IdealControllerProgram(limits, pv, demand, rated, efficiency)

	return program.solve(caps)


def test_a_house_with_sun_covers_what_a_house_without_it_cannot_serve_itself():
	# house 1 needs 60 Wh, its own battery gives 27, so 33 must arrive; house 0 has 100 Wh spare and the network
	# passes 81% of what is sent: 40.74 Wh sent is enough
	unmet = solve([[100.0, 0.0]], [[0.0, 60.0]])

	assert unmet.tolist() == pytest.approx([0.0, 0.0], abs=1e-6)


def test_a_converter_rating_limits_how_much_can_be_shared():
	# at most 10 Wh may be sent, so 8.1 Wh arrives and 33 - 8.1 = 24.9 Wh stays unmet
	unmet = solve([[100.0, 0.0]], [[0.0, 60.0]], rated=10.0)

	assert unmet.tolist() == pytest.approx([0.0, 24.9], abs=1e-6)


def test_with_no_network_each_house_stands_alone():
	unmet = solve([[100.0, 0.0]], [[0.0, 60.0]], efficiency=0.0)

	assert unmet.tolist() == pytest.approx([0.0, 33.0], abs=1e-6)


def test_a_battery_carries_sun_from_one_hour_to_a_later_one():
	# 80 Wh of sun in hour 0, charge limit 50 Wh in, 45 stored: 95 Wh held, (95 - 20) x 0.9 = 67.5 Wh delivered
	unmet = solve([[80.0], [0.0]], [[0.0], [70.0]])

	assert unmet.tolist() == pytest.approx([2.5], abs=1e-6)


def test_a_cap_on_each_house_is_respected_when_it_can_be_met():
	unmet = solve([[100.0, 0.0]], [[0.0, 60.0]], rated=10.0, caps=[0.0, 30.0])

	assert unmet[1] <= 30.0 + 1e-6


def test_a_cap_that_cannot_be_met_is_reported():
	with pytest.raises(ValueError, match="could not be solved"):
		solve([[100.0, 0.0]], [[0.0, 60.0]], efficiency=0.0, caps=[0.0, 1.0])


def test_with_no_sun_each_battery_gives_27_wh_and_the_rest_is_unmet():
	# 50 Wh stored, 20 Wh minimum, 90% efficient: 27 Wh each; house 0 needs 40 so 13 is unmet, house 1 needs 8
	unmet = solve([[0.0, 0.0]], [[40.0, 8.0]], efficiency=0.0)

	assert unmet.tolist() == pytest.approx([13.0, 0.0], abs=1e-6)
