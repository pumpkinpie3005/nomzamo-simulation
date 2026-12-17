"""Runs the full hour-by-hour study on the sized village and the chosen layout (T27d, D17)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.cancel_token import NEVER_CANCELLED
from backend.app.engine.community_study import CommunityStudy
from backend.app.engine.local_first_trade_matcher import LocalFirstTradeMatcher
from backend.app.engine.seller_guarantee_policy import SellerGuaranteePolicy
from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.sized_check_result import SizedCheckResult
from backend.app.engine.unrestricted_policy import UnrestrictedPolicy


class SizedStudyCheck:
	"""Gives the houses their linked sizes, lays the chosen cable, and simulates every hour."""

	def __init__(
		self,
		converters,
		bus_voltage_volts,
		max_voltage_swing_fraction=defaults.MAX_VOLTAGE_DEVIATION_FRACTION,
	):
		# the same converters, bus voltage and voltage band as the sizing and the cable choice used
		self._converters = converters
		self._bus_voltage = bus_voltage_volts
		self._swing = max_voltage_swing_fraction

		return

	def run(
		self,
		inputs,
		profiles,
		layout_cost,
		topology,
		recorded_house_indices=None,
		token=NEVER_CANCELLED,
	):
		# the topology must already carry the chosen cable; layout_cost holds the sizes for each cohort
		settings = inputs.settings
		sizing = layout_cost.sizing
		sized = inputs.population.with_equipment(
			profiles.names, sizing.linked_panel_watts, sizing.linked_battery_watt_hours
		)
		study = CommunityStudy(
			sized.pv_fleet(),
			sized.battery_fleet(),
			LocalFirstTradeMatcher(
				topology,
				self._converters,
				self._bus_voltage,
				max_voltage_swing_fraction=self._swing,
			),
			SettlementCalculator(settings.tariffs),
			SellerGuaranteePolicy() if settings.no_house_worse_off else UnrestrictedPolicy(),
		)
		wallets = np.full(sized.count, defaults.WALLET_STARTING_BALANCE_RAND)
		result = study.run_in_chunks(
			inputs.chunks(), inputs.time_axis.hour_count, wallets, recorded_house_indices, token
		)

		return SizedCheckResult(result, sized, settings.allowed_unmet_demand_fraction)
