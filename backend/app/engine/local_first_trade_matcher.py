"""Matches sellers and buyers one hour at a time, nearest first, with buyers paying the cable loss (D10)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.local_first_pass import LocalFirstPass
from backend.app.engine.local_trade_result import LocalTradeResult
from backend.app.engine.loss_attribution import LossAttribution
from backend.app.engine.tier_trade import TierTrade
from backend.app.engine.tree_capacity import TreeCapacity


class LocalFirstTradeMatcher:
	"""Solar energy is matched before battery energy; inside a tier, sellers and buyers close together meet first."""

	def __init__(
		self,
		topology,
		converters,
		bus_voltage_volts,
		step_hours=defaults.TIME_STEP_HOURS,
		max_voltage_swing_fraction=defaults.MAX_VOLTAGE_DEVIATION_FRACTION,
	):
		# the converters give each house its efficiency and rating; the topology gives the cables and their limits
		count = topology.house_count
		self._topology = topology
		self._house_count = count
		self._efficiency = np.broadcast_to(converters.efficiency, (count,))
		self._rated_watt_hours = np.broadcast_to(converters.rated_watts, (count,)) * step_hours
		self._capacity = TreeCapacity(
			topology, bus_voltage_volts, step_hours, max_voltage_swing_fraction
		).watt_hours_above_each_node()
		self._attribution = LossAttribution(topology, bus_voltage_volts, step_hours)

		return

	def match(self, solar_offer_watt_hours, storage_offer_watt_hours, wanted_watt_hours):
		# energy at the house terminals; a house may not sell and buy in the same hour
		solar, storage, wanted = self._checked(
			solar_offer_watt_hours, storage_offer_watt_hours, wanted_watt_hours
		)
		want = np.minimum(wanted, self._rated_watt_hours * self._efficiency)
		solar_trade, solar_flow = self._match_tier(
			np.minimum(solar, self._rated_watt_hours), want, self._capacity
		)
		room_left = np.maximum(self._capacity - solar_flow, 0.0)
		still_wanted = want - solar_trade.received_watt_hours
		storage_offer = np.minimum(storage, self._rated_watt_hours)
		storage_trade, _ = self._match_tier(storage_offer, still_wanted, room_left)

		return LocalTradeResult(solar_trade, storage_trade)

	def _checked(self, solar, storage, wanted):
		# one non-negative number per house, and nobody both buys and sells in one hour
		arrays = [np.asarray(values, dtype=float) for values in (solar, storage, wanted)]
		if any(values.shape != (self._house_count,) for values in arrays):
			raise ValueError(
				"Give one solar offer, one storage offer and one wanted amount per house."
			)

		if any(np.any(values < 0) for values in arrays):
			raise ValueError("Offered and wanted energy cannot be negative.")

		if np.any(((arrays[0] > 0) | (arrays[1] > 0)) & (arrays[2] > 0)):
			raise ValueError("A house cannot sell and buy in the same hour.")

		return arrays

	def _padded(self, house_values):
		# the pass works on every node; junctions neither sell nor buy
		values = np.zeros(self._topology.node_count)
		values[: self._house_count] = house_values

		return values

	def _match_tier(self, offer, want, capacity):
		# one price tier: match, then settle who pays what loss, then read the answer house by house
		supply = self._padded(offer * self._efficiency)
		draw = self._padded(want / self._efficiency)
		if supply.sum() <= 0 or draw.sum() <= 0:
			return TierTrade.empty(self._house_count), np.zeros(self._topology.node_count)

		outcome, loss_share = self._settle_losses(
			supply, draw, LocalFirstPass(self._topology, capacity)
		)
		up, down = outcome.edge_flows_up_and_down()

		return self._tier_trade(outcome, loss_share, supply, draw), up + down

	def _settle_losses(self, supply, draw, matching):
		# buyers must ask the sellers for a little more than they receive to cover the loss on the way, and the
		# loss depends on how much is traded, so ask, match, measure the loss, and repeat until steady
		loss_share = np.zeros(supply.size)
		for _ in range(defaults.MATCH_MAX_ITERATIONS):
			outcome = matching.run(supply, draw / (1.0 - loss_share))
			measured = self._attribution.cost_per_served_watt_hour(outcome)
			new_share = np.clip(measured, 0.0, defaults.MAX_PATH_LOSS_FRACTION)
			moved = float(np.abs(new_share - loss_share).max())
			loss_share = new_share
			if moved < defaults.MATCH_TOLERANCE:
				break

		return outcome, loss_share

	def _tier_trade(self, outcome, loss_share, supply, draw):
		# bus-side figures from the pass become terminal figures for each house
		count = self._house_count
		delivered = (draw * outcome.served_share)[:count]
		cable_loss = delivered * loss_share[:count] / (1.0 - loss_share[:count])
		sold_bus = (supply * outcome.sold_share)[:count]
		sent = sold_bus / self._efficiency
		received = delivered * self._efficiency
		asked_for = delivered + cable_loss
		sent_for_buyers = self._share_of_sent(sent, asked_for)
		converter_loss = float((sent - sold_bus).sum() + (delivered - received).sum())

		return TierTrade(sent, received, sent_for_buyers, cable_loss.sum(), converter_loss)

	@staticmethod
	def _share_of_sent(sent, asked_for):
		# what the sellers put in, divided among the buyers in proportion to what each asked for
		if asked_for.sum() <= 0:
			return np.zeros(asked_for.shape)

		return asked_for * (sent.sum() / asked_for.sum())
