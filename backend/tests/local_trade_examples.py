"""Small networks and a matcher shared by the local-first matcher tests."""

import numpy as np

from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.local_first_trade_matcher import LocalFirstTradeMatcher
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0
NEAR = 1e-6  # a cable so short that its loss is negligible


def matcher_for(parents, lengths, house_count, efficiency=1.0, rated=500.0, swing=1.0):
	# the voltage swing limit is off (100%) unless a test is about it
	network = network_with_lengths(parents, lengths, house_count)
	converters = ConverterModel(efficiency, 0.0, rated)

	return LocalFirstTradeMatcher(network, converters, BUS, max_voltage_swing_fraction=swing)


def user_example_matcher(far_metres=200.0):
	# houses 0 and 1 (sellers) and 3 (buyer) hang off a near junction 6; house 2 (a seller) is far away on its own
	# cable; house 4 hangs off the root junction 5 and does nothing
	parents = [6, 6, 5, 6, 5, -1, 5]
	lengths = [5.0, 5.0, far_metres, 5.0, 20.0, 5.0]

	return matcher_for(parents, lengths, 5)


def zeros(count=5):
	# an hour in which nothing is offered or wanted
	return np.zeros(count)
