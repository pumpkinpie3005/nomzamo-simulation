"""Checks layout comparison on two houses and a hub, with every number worked out by hand.

Two cohorts of one house each (the sizing case of T24) with 1 R per watt of panel, one-year lives and no interest, so a
rand of panel costs a rand a year. Converters are lossless. A typical trade of 10 Wh over 2 cables of length L (2.5 mm2,
0.01376 ohm per metre out and back) loses 10 x 2 x 0.01376 L / 144 of what is sent, so the pool efficiency is
1 - 0.0019111 L, and each cohort's panel is 10 / (1 + efficiency) watts. Cables cost 0.018, 0.028, 0.065 and 0.1 R/m
(2.5, 4, 10, 16 mm2). House 0 sells 5 W while house 1 draws 5 W, each over its own cable.
"""

import pytest

from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_type import CableType
from backend.tests.two_house_layouts import (
	DEMAND,
	HOUSE_POWER,
	SUN,
	compare,
	comparer,
	star,
)


def test_each_layout_costs_its_linked_panels_plus_its_cable():
	# 10 m arms: efficiency 0.980889, panels 2 x 10 / 1.980889 = 10.0967 R; 2.5 mm2 over 20 m is 0.36 R
	# 100 m arms: efficiency 0.808889, panels 2 x 10 / 1.808889 = 11.0565 R; house 1 sags 5.03% on 2.5 mm2, so
	# 4 mm2 (3.1%) is chosen: 200 m at 0.028 R is 5.6 R
	ranking = compare({"short": star(10.0), "long": star(100.0)})
	short, long = ranking.ranked()

	assert short.name == "short"
	assert short.equipment_rand_per_year == pytest.approx(20 / 1.980889, abs=1e-4)
	assert short.cable_rand_per_year == pytest.approx(0.36, abs=1e-9)
	assert short.chosen_cable_name() == "2.5 mm2"
	assert long.name == "long"
	assert long.equipment_rand_per_year == pytest.approx(20 / 1.808889, abs=1e-4)
	assert long.cable_rand_per_year == pytest.approx(5.6, abs=1e-9)
	assert long.chosen_cable_name() == "4 mm2"


def test_the_ranking_says_how_much_linking_saves_against_standing_alone():
	# standing alone costs 2 x 10 W of panel = 20 R; the short layout costs 10.0967 + 0.36
	ranking = compare({"long": star(100.0), "short": star(10.0)})

	assert ranking.standalone_rand_per_year == pytest.approx(20.0, abs=1e-6)
	assert ranking.best().name == "short"
	assert ranking.linking_pays()
	assert ranking.saving_rand_per_year() == pytest.approx(20 - 20 / 1.980889 - 0.36, abs=1e-4)


def test_linking_does_not_pay_when_the_cable_costs_more_than_the_panels_it_saves():
	# cables 1000 times dearer: 2.5 mm2 over 20 m is 360 R a year against a panel saving of about 9.9 R
	dear = CableCatalogue(
		[
			CableType("2.5 mm2", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0),
			CableType("4 mm2", "copper", 4.0, 0.0172, 30.0, 28.0, 1.0),
		]
	)
	ranking = comparer(dear).compare({"short": star(10.0)}, DEMAND, SUN, (1, 1), HOUSE_POWER, 0.0)

	assert not ranking.linking_pays()
	assert ranking.best().name == "short"
	assert ranking.saving_rand_per_year() == pytest.approx(20 - 20 / 1.980889 - 360.0, abs=1e-4)


def test_a_layout_keeps_the_sizes_behind_its_equipment_cost():
	# 10 m arms: each cohort's linked panel is 10 / 1.980889 W (no battery is bought at this battery price)
	best = compare({"short": star(10.0)}).best()

	assert best.sizing.linked_panel_watts.tolist() == pytest.approx([10 / 1.980889] * 2, abs=1e-4)
	assert best.sizing.linked_battery_watt_hours.tolist() == pytest.approx([0.0, 0.0], abs=1e-6)
