"""Two houses and a hub, shared by the layout comparison tests. See test_layout_comparer for the hand numbers."""

import numpy as np

from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_size_selector import CableSizeSelector
from backend.app.engine.cable_type import CableType
from backend.app.engine.community_sizing_optimiser import CommunitySizingOptimiser
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.app.engine.layout_comparer import LayoutComparer
from backend.app.engine.pooled_network_estimator import PooledNetworkEstimator
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0
COSTS = CostAssumptions(
	pv_rand_per_watt=1.0,
	pv_lifetime_years=1,
	battery_rand_per_watt_hour=1000.0,
	battery_lifetime_years=1,
	cable_lifetime_years=1,
	discount_rate=0.0,
)
CATALOGUE = CableCatalogue(
	[
		CableType("2.5 mm2", "copper", 2.5, 0.0172, 22.0, 0.018, 1.0),
		CableType("4 mm2", "copper", 4.0, 0.0172, 30.0, 0.028, 1.0),
		CableType("10 mm2", "copper", 10.0, 0.0172, 52.0, 0.065, 1.0),
		CableType("16 mm2", "copper", 16.0, 0.0172, 70.0, 0.1, 1.0),
	]
)
DEMAND = np.array([[10.0, 0.0], [0.0, 10.0]])
SUN = np.ones((2, 2))
HOUSE_POWER = [[5.0, -5.0]]


def comparer(catalogue=CATALOGUE):
	converters = ConverterModel(1.0, 0.0, 500.0)
	limits = ElectricalLimits(0.05, 50.0)

	return LayoutComparer(
		PooledNetworkEstimator(BUS, typical_trade_watt_hours=10.0, max_voltage_swing_fraction=0.05),
		CommunitySizingOptimiser(COSTS),
		CableSizeSelector(catalogue, BUS, converters, limits),
		converters,
		COSTS,
	)


def star(length):
	# houses 0 and 1 on a cable of the given length each, joined at a hub that is the root
	return network_with_lengths([2, 2, -1], [length, length], 2)


def compare(layouts, house_power=HOUSE_POWER):
	return comparer().compare(layouts, DEMAND, SUN, (1, 1), house_power, 0.0)
