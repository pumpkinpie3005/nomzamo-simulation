"""A made-up village of any size for timing the study. Not used by tests of results (T22)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.battery_fleet import BatteryFleet
from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.cable_type import CableType
from backend.app.engine.community_study import CommunityStudy
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.local_first_trade_matcher import LocalFirstTradeMatcher
from backend.app.engine.network_topology import NetworkTopology
from backend.app.engine.pv_fleet import PvFleet
from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.tariff_settings import TariffSettings

SEED = 7  # the same village every time, so timings can be compared between runs
BUS_VOLTS = 12.0  # the picogrid bus voltage
VOLTAGE_SWING = 0.2  # allowed sag, generous so that trading happens
CABLE = CableType(
	"benchmark", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0
)  # same cable as the tests use
PANEL_WATTS = (20.0, 100.0, 200.0)  # a mix of panel sizes
BATTERY_WATT_HOURS = 100.0  # one battery size for everyone


class SyntheticVillage:
	"""Houses hang from a binary tree of short cables. Demand and sun are made up hour by hour."""

	def __init__(self, house_count):
		# every random number comes from one seed, so the same village is built each time
		self._count = house_count
		self._generator = np.random.default_rng(SEED)
		self._study = self._build_study()

		return

	def _build_study(self):
		# the equipment, the network and the rules, joined into a study
		count = self._count
		parents = np.concatenate([np.arange(1, count + 1) // 2 - 1, [-1]])
		parents[0] = count  # house 0 hangs off the root junction
		lengths = self._generator.uniform(5.0, 20.0, count)
		segments = CableSegmentSet.uniform(CableCatalogue([CABLE]), lengths, "benchmark")
		topology = NetworkTopology(parents, count, segments)
		converters = ConverterModel.from_defaults()
		matcher = LocalFirstTradeMatcher(
			topology, converters, BUS_VOLTS, max_voltage_swing_fraction=VOLTAGE_SWING
		)
		panels = PvFleet(self._generator.choice(PANEL_WATTS, count))
		batteries = BatteryFleet(capacity_watt_hours=np.full(count, BATTERY_WATT_HOURS))
		tariffs = TariffSettings()

		return CommunityStudy(
			panels, batteries, matcher, SettlementCalculator(tariffs), SellerGuaranteePolicy()
		)

	def hour_chunks(self, hour_count, hours_per_chunk):
		# made-up demand and sun, produced a chunk at a time so memory stays small however long the run is
		for first in range(0, hour_count, hours_per_chunk):
			hours = np.arange(first, min(first + hours_per_chunk, hour_count))
			sun_shape = np.clip(np.sin((hours % 24 - 6) / 12 * np.pi), 0.0, None)
			sun = sun_shape[:, None] * np.ones((1, self._count))
			demand = self._generator.uniform(0.0, 40.0, (hours.size, self._count))
			yield demand, sun

		return

	def run(self, hour_count, hours_per_chunk=defaults.CHUNK_HOURS):
		# runs the whole study, keeping hourly detail for two houses only, and returns its result
		chunks = self.hour_chunks(hour_count, hours_per_chunk)

		return self._study.run_in_chunks(chunks, hour_count, np.full(self._count, 50.0), [0, 1])
