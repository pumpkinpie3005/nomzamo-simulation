"""Matches sellers and buyers across the network, for one hour at a time (assumption D10)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.cable_flow_estimate import CableFlowEstimate
from backend.app.engine.trade_result import TradeResult


class NetworkTradeMatcher:
	"""Pro-rata matching: all sellers share the sale equally, and all buyers share the shortage equally."""

	def __init__(
		self,
		topology,
		converters,
		bus_voltage_volts,
		step_hours=defaults.TIME_STEP_HOURS,
		max_voltage_swing_fraction=defaults.MAX_VOLTAGE_DEVIATION_FRACTION,
	):
		# the converters give each house its efficiency and rating; the cables give the loss
		count = topology.house_count
		self._efficiency = np.broadcast_to(converters.efficiency, (count,))
		self._rated_watt_hours = np.broadcast_to(converters.rated_watts, (count,)) * step_hours
		self._cables = CableFlowEstimate(topology, bus_voltage_volts, step_hours)
		self._house_count = count
		self._max_voltage_swing = max_voltage_swing_fraction

		return

	def match(self, sellable_watt_hours, wanted_watt_hours):
		# energy at the house terminals; sellers put energy in, buyers take energy out
		offer, want = self._limited_by_converters(
			*self._checked(sellable_watt_hours, wanted_watt_hours)
		)
		supply_bus = offer * self._efficiency
		demand_bus = want / self._efficiency
		if supply_bus.sum() <= 0 or demand_bus.sum() <= 0:
			return self._result(np.zeros(self._house_count), np.zeros(self._house_count))

		seller_share, buyer_share = self._shares_inside_cable_limits(supply_bus, demand_bus)

		return self._result(offer * seller_share, want * buyer_share)

	def _checked(self, sellable, wanted):
		# one non-negative number per house, and nobody both buys and sells in one hour
		sellable = np.asarray(sellable, dtype=float)
		wanted = np.asarray(wanted, dtype=float)
		if sellable.shape != (self._house_count,) or wanted.shape != (self._house_count,):
			raise ValueError("Give one sellable and one wanted amount per house.")

		if np.any(sellable < 0) or np.any(wanted < 0):
			raise ValueError("Sellable and wanted energy cannot be negative.")

		if np.any((sellable > 0) & (wanted > 0)):
			raise ValueError("A house cannot sell and buy in the same hour.")

		return sellable, wanted

	def _limited_by_converters(self, sellable, wanted):
		# a seller cannot push more than its converter accepts; a buyer cannot receive more than it delivers
		return (
			np.minimum(sellable, self._rated_watt_hours),
			np.minimum(wanted, self._rated_watt_hours * self._efficiency),
		)

	def _shares_inside_cable_limits(self, supply_bus, demand_bus):
		# if the cables are pushed past their current or voltage limit the buyers' limit is cut and the balance
		# found again; if that cut too far (loss falls faster than the trade) it is raised again
		tolerance = defaults.MATCH_LOADING_TOLERANCE
		buyer_limit = self._first_buyer_limit(supply_bus, demand_bus)
		for _ in range(defaults.MATCH_CABLE_ROUNDS):
			seller_share, buyer_share, reading = self._balanced_shares(
				supply_bus, demand_bus, buyer_limit
			)
			stress = reading.stress(self._max_voltage_swing)
			too_high = stress > 1.0 + tolerance
			too_low = stress < 1.0 - tolerance and buyer_limit < 1.0
			if not (too_high or too_low):
				break

			buyer_limit = 1.0 if stress <= 0 else min(1.0, buyer_share / stress)

		return seller_share, buyer_share

	@staticmethod
	def _lossless_shares(supply_bus, demand_bus, buyer_limit):
		# the shares that would balance if the cables lost nothing: whichever side is short is served in full
		supply, demand = supply_bus.sum(), demand_bus.sum()

		return min(1.0, buyer_limit * demand / supply), min(buyer_limit, supply / demand)

	def _first_buyer_limit(self, supply_bus, demand_bus):
		# with no loss the flows grow in step with the trade, so one division brings the worst cable or node
		# to its limit; the later rounds only have to correct for the loss, which keeps them from running away
		seller_share, buyer_share = self._lossless_shares(supply_bus, demand_bus, 1.0)
		reading = self._cables.of(seller_share * supply_bus, buyer_share * demand_bus)
		stress = reading.stress(self._max_voltage_swing)

		return 1.0 if stress <= 1.0 else buyer_share / stress

	def _balanced_shares(self, supply_bus, demand_bus, buyer_limit):
		# energy in must equal energy out plus cable loss; the loss depends on the shares, so repeat until
		# steady, starting from the shares that would balance with no loss
		seller_share, buyer_share = self._lossless_shares(supply_bus, demand_bus, buyer_limit)
		for _ in range(defaults.MATCH_MAX_ITERATIONS):
			reading = self._cables.of(seller_share * supply_bus, buyer_share * demand_bus)
			new_seller, new_buyer = self._next_shares(
				supply_bus, demand_bus, buyer_limit, reading.loss_watt_hours
			)
			moved = abs(new_seller - seller_share) + abs(new_buyer - buyer_share)
			seller_share, buyer_share = new_seller, new_buyer
			if moved < defaults.MATCH_TOLERANCE:
				break

		reading = self._cables.of(seller_share * supply_bus, buyer_share * demand_bus)

		return seller_share, buyer_share, reading

	@staticmethod
	def _next_shares(supply_bus, demand_bus, buyer_limit, loss):
		# enough supply: buyers get all they may, and sellers send just what buyers and cables need;
		# short of supply: sellers send everything and the buyers share what is left after the loss
		needed = (buyer_limit * demand_bus.sum() + loss) / supply_bus.sum()
		if needed <= 1.0:
			return needed, buyer_limit

		return 1.0, float(np.clip((supply_bus.sum() - loss) / demand_bus.sum(), 0.0, buyer_limit))

	def _result(self, sent, received):
		# the losses follow from what was sent and received, so the balance check ties them together
		injected = sent * self._efficiency
		drawn = received / self._efficiency
		cable_loss = self._cables.of(injected, drawn).loss_watt_hours
		converter_loss = float((sent - injected).sum() + (drawn - received).sum())

		return TradeResult(sent, received, cable_loss, converter_loss)
