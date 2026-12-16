"""A small star network and matcher shared by the trade matcher tests."""

from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.network_trade_matcher import NetworkTradeMatcher
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0


def star_matcher(lengths, efficiency=1.0, rated=500.0, bus=BUS, swing=1.0):
	# a hub (not a house) with one cable to each of the houses; the voltage swing limit is off (100%)
	# unless a test is about it
	houses = len(lengths)
	network = network_with_lengths([houses] * houses + [-1], lengths, houses)

	return NetworkTradeMatcher(
		network, ConverterModel(efficiency, 0.0, rated), bus, max_voltage_swing_fraction=swing
	)
