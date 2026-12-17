"""Every cable segment of a network, held as arrays so one operation covers all of them (D3)."""

import numpy as np


class CableSegmentSet:
	"""Lengths and cable choices for N segments. Loss and drop for any hours come out in one step."""

	def __init__(self, catalogue, lengths_metres, cable_indices):
		# a segment of zero length or an unknown cable would give silent nonsense, so refuse both
		self._catalogue = catalogue
		self._lengths = np.array(lengths_metres, dtype=float)
		self._cable_indices = np.array(cable_indices, dtype=int)
		self._check()
		self._loop_resistance = (
			2.0 * self._lengths * catalogue.resistance_ohms_per_metre()[self._cable_indices]
		)

		return

	@classmethod
	def uniform(cls, catalogue, lengths_metres, cable_name):
		# the same cable on every segment, which is how a first layout is priced

		return cls(
			catalogue,
			lengths_metres,
			np.full(len(lengths_metres), catalogue.index_of(cable_name)),
		)

	def _check(self):
		# one length and one cable per segment, lengths above zero, cables that exist
		if self._lengths.size == 0 or self._lengths.size != self._cable_indices.size:
			raise ValueError(
				"Every segment needs a length and a cable, and there must be at least one."
			)

		if not np.all(np.isfinite(self._lengths)) or np.any(self._lengths <= 0):
			raise ValueError("Segment lengths must be above zero.")

		in_range = (self._cable_indices >= 0) & (self._cable_indices < len(self._catalogue.names))
		if not np.all(in_range):
			raise ValueError("A segment uses a cable that is not in the catalogue.")

		return

	@property
	def count(self):
		# number of segments

		return int(self._lengths.size)

	def lengths_metres(self):
		# a copy, one length per segment

		return self._lengths.copy()

	def cable_indices(self):
		# a copy, the catalogue position of each segment's cable

		return self._cable_indices.copy()

	def with_uniform_cable(self, cable_name, catalogue=None):
		# a new set with the same lengths and one cable everywhere; this set is not changed.
		# A different catalogue may be given, so cables can be chosen from the engineer's own list

		return CableSegmentSet.uniform(catalogue or self._catalogue, self._lengths, cable_name)

	def loop_resistance_ohms(self):
		# out and back, per segment

		return self._loop_resistance.copy()

	def loss_watts(self, current_amps):
		# current squared times loop resistance; the last axis of the current is the segments
		return np.square(self._checked(current_amps)) * self._loop_resistance

	def voltage_drop_volts(self, current_amps):
		# the size of the drop along each segment, whichever way the current flows
		return np.abs(self._checked(current_amps)) * self._loop_resistance

	def loading_fraction(self, current_amps):
		# the share of each cable's safe current that is in use
		limits = self._catalogue.max_current_amps()[self._cable_indices]

		return np.abs(self._checked(current_amps)) / limits

	def exceeds_limit(self, current_amps):
		# true where the current is above the cable's safe current
		return self.loading_fraction(current_amps) > 1.0

	def cost_rand_each(self):
		# purchase cost of every segment
		prices = self._catalogue.cost_rand_per_metre()[self._cable_indices]

		return prices * self._lengths

	def capital_cost_rand(self):
		# purchase cost of all the cable

		return float(self.cost_rand_each().sum())

	def _checked(self, current_amps):
		# the current must have one value per segment on its last axis
		current = np.asarray(current_amps, dtype=float)
		if current.shape[-1] != self.count:
			raise ValueError(
				f"The current must have one value for each of the {self.count} segments."
			)

		return current
