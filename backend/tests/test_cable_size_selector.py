"""Checks the cable selector on one house 100 m from the root, with answers worked out by hand.

A 10 W draw settles at V where V^2 - 12 V + R x 10 = 0, for loop resistance R of the whole cable:
2.5 mm2 (1.376 ohm) gives 10.716 V, 4 mm2 (0.86 ohm) 11.234 V, 10 mm2 (0.344 ohm) 11.706 V, 16 mm2 (0.215 ohm) 11.818 V.
The band is 5% (11.4 V to 12.6 V). Losses are R x I^2 against the power the root feeds in.
"""

import pytest

from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_selection import CableSelection
from backend.app.engine.cable_size_selector import CableSizeSelector
from backend.app.engine.cable_type import CableType
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0


def cable(name, area, price, safe_amps=30.0):
	# copper with a resistivity that makes 100 m of 2.5 mm2 cost 1.376 ohms out and back
	return CableType(name, "copper", area, 0.0172, safe_amps, price, 1.0)


# listed out of price order on purpose, so the selector has to sort
CATALOGUE = CableCatalogue(
	[
		cable("10 mm2", 10.0, 65.0),
		cable("2.5 mm2", 2.5, 18.0),
		cable("16 mm2", 16.0, 100.0),
		cable("4 mm2", 4.0, 28.0),
	]
)


def selector(loss=None, deviation=0.05, catalogue=CATALOGUE):
	limits = ElectricalLimits(deviation, 50.0, max_loss_fraction=loss)

	return CableSizeSelector(catalogue, BUS, ConverterModel(1.0, 0.0, 500.0), limits)


def select(power_watts=10.0, **limits):
	network = network_with_lengths([-1, 0], [100.0])

	return selector(**limits).select(network, [[0.0, -power_watts]])


def test_the_cheapest_cable_that_keeps_the_voltage_inside_the_band_wins():
	# 2.5 mm2 sags 10.7% and 4 mm2 sags 6.4%, both past 5%; 10 mm2 sags 2.4% and passes
	selection = select()

	assert selection.chosen.cable_name == "10 mm2"
	assert selection.chosen.capital_cost_rand == pytest.approx(6500.0)
	assert [trial.cable_name for trial in selection.rejected()] == ["2.5 mm2", "4 mm2"]


def test_the_reasons_a_cheaper_cable_failed_are_kept():
	selection = select()

	assert selection.rejected()[0].reasons()[0].startswith("1 node(s) stray more than 5%")
	assert selection.cheapest_failure_reasons() == selection.rejected()[0].reasons()


def test_a_light_load_is_served_by_the_cheapest_cable():
	# 1 W on 2.5 mm2 settles at 11.884 V, 1% down
	selection = select(power_watts=1.0)

	assert selection.chosen.cable_name == "2.5 mm2"
	assert selection.rejected() == []


def test_a_loss_limit_pushes_the_choice_to_a_thicker_cable():
	# 10 mm2 loses 0.251 W of 10.251 W fed in (2.4%); a 2% limit rejects it and 16 mm2 loses 1.5%
	selection = select(loss=0.02)

	assert selection.chosen.cable_name == "16 mm2"
	assert selection.rejected()[-1].cable_name == "10 mm2"
	assert "cable loss" in selection.rejected()[-1].report.broken_rules()


def test_a_cable_with_too_low_a_safe_current_is_rejected_even_if_the_voltage_is_fine():
	# 1 W is 0.084 A, but a 0.05 A cable cannot carry it, so the next dearest cable takes over
	catalogue = CableCatalogue(
		[cable("weak", 2.5, 10.0, safe_amps=0.05), cable("strong", 4.0, 20.0)]
	)
	selection = select(power_watts=1.0, catalogue=catalogue, deviation=0.5)

	assert selection.chosen.cable_name == "strong"
	assert selection.rejected()[0].report.broken_rules() == ["cable current"]


def test_nothing_passes_when_the_load_is_beyond_every_cable():
	# 500 W cannot be drawn through 100 m of any cable in the catalogue at this voltage
	selection = select(power_watts=500.0)

	assert not selection.has_choice()
	assert selection.chosen is None
	assert len(selection.rejected()) == 4
	assert selection.cheapest_failure_reasons()


def test_the_selector_stops_at_the_first_cable_that_passes():
	# the cheaper two fail and the third passes, so the dearest cable is never tried
	selection = select()

	assert len(selection.rejected()) + 1 == 3


def test_every_hour_given_must_pass():
	# a quiet hour and a heavy hour: the heavy one decides, and an idle first hour does not hide it
	network = network_with_lengths([-1, 0], [100.0])
	selection = selector().select(network, [[0.0, -1.0], [0.0, -10.0]])

	assert selection.chosen.cable_name == "10 mm2"


def test_a_selection_with_no_trials_has_no_choice():
	selection = CableSelection([])

	assert not selection.has_choice()
	assert selection.cheapest_failure_reasons() == []
