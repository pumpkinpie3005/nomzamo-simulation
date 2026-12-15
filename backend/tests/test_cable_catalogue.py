"""Checks the list of cables an engineer can pick from."""

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_type import CableType


def small_catalogue():
	return CableCatalogue(
		[
			CableType("big copper", "copper", 10.0, 0.0172, 52.0, 65.0, 1.0),
			CableType("small copper", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0),
			CableType("alu", "aluminium", 16.0, 0.0283, 55.0, 35.0, 1.0),
		]
	)


def test_cables_are_found_by_name_and_by_position():
	catalogue = small_catalogue()

	assert catalogue.names == ("big copper", "small copper", "alu")
	assert catalogue.index_of("alu") == 2
	assert catalogue.type_at(1).name == "small copper"


def test_an_unknown_name_is_refused_and_the_choices_are_listed():
	with pytest.raises(ValueError, match="small copper"):
		small_catalogue().index_of("gold")


def test_the_columns_of_numbers_line_up_with_the_names():
	catalogue = small_catalogue()

	assert catalogue.max_current_amps().tolist() == [52.0, 22.0, 55.0]
	assert catalogue.cost_rand_per_metre().tolist() == [65.0, 18.0, 35.0]
	assert catalogue.resistance_ohms_per_metre()[1] == pytest.approx(0.00688)


def test_cheapest_first_orders_by_price_per_metre():
	assert small_catalogue().cheapest_first().tolist() == [1, 2, 0]


def test_the_materials_are_listed_once_each_in_the_order_first_seen():
	assert small_catalogue().materials == ("copper", "aluminium")


def test_two_cables_with_the_same_name_or_an_empty_list_are_refused():
	cable = CableType("same", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0)

	with pytest.raises(ValueError, match="twice"):
		CableCatalogue([cable, cable])

	with pytest.raises(ValueError, match="at least one"):
		CableCatalogue([])


def test_the_returned_arrays_are_copies():
	catalogue = small_catalogue()
	catalogue.cost_rand_per_metre()[:] = 0.0

	assert catalogue.cost_rand_per_metre()[0] == 65.0


def test_the_default_catalogue_has_every_row_of_the_default_table_and_the_warm_factor():
	catalogue = CableCatalogue.from_defaults()

	assert len(catalogue.names) == len(defaults.CABLE_TABLE)
	first = catalogue.type_at(0)
	expected = (
		defaults.CABLE_RESISTANCE_WARM_FACTOR
		* defaults.CABLE_RESISTIVITY_OHM_SQUARE_MM_PER_METRE["copper"]
		/ 1.5
	)
	assert first.resistance_ohms_per_metre() == pytest.approx(expected)


def test_a_table_row_with_an_unknown_material_is_refused_with_a_plain_message():
	with pytest.raises(ValueError, match="no resistivity.*gold"):
		CableCatalogue.from_table([("gold", 2.5, 22.0, 18.0)], {"copper": 0.0172}, 1.0)


def test_every_default_cable_has_a_current_limit_and_a_price_above_zero():
	catalogue = CableCatalogue.from_defaults()

	assert np.all(catalogue.max_current_amps() > 0)
	assert np.all(catalogue.cost_rand_per_metre() > 0)
