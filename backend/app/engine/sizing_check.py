"""Whether each house really meets the service target with the equipment it was given."""

import numpy as np


class SizingCheck:
	"""Unmet demand per house, from simulating the sized equipment hour by hour with no network."""

	def __init__(self, unmet_fraction, allowed_unmet_fraction, tolerance):
		# the tolerance stops solver rounding from failing a house that sits exactly on the target
		self._unmet_fraction = np.array(unmet_fraction, dtype=float)
		self._allowed = allowed_unmet_fraction
		self._tolerance = tolerance

		return

	@property
	def unmet_fraction(self):
		# share of each house's demand that went unserved

		return self._unmet_fraction.copy()

	@property
	def meets_target(self):
		# true for each house within the allowed share

		return self._unmet_fraction <= self._allowed + self._tolerance

	def houses_meeting_target(self):
		# how many houses are within the target

		return int(self.meets_target.sum())

	def share_meeting_target(self):
		# the share of the village within the target; 1 for an empty village

		return float(self.meets_target.mean()) if self._unmet_fraction.size else 1.0
