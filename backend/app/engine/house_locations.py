"""Where each house stands. Personal data under POPIA: never committed or logged (assumption E4)."""

import numpy as np

from backend.app import defaults


class HouseLocations:
	"""Latitude and longitude for every house, plus distances in metres worked out from them."""

	def __init__(self, labels, latitudes, longitudes, cohort_names=None):
		# the arrays are copied so nothing outside can move a house
		self.labels = tuple(labels)
		self._latitudes = np.array(latitudes, dtype=float)
		self._longitudes = np.array(longitudes, dtype=float)
		self.cohort_names = None if cohort_names is None else tuple(cohort_names)
		self._check_consistency()
		self._positions_metres = self._project_to_metres()

		return

	def _check_consistency(self):
		# one label, one latitude and one longitude (and one cohort name, if given) for each house
		sizes = {len(self.labels), self._latitudes.size, self._longitudes.size}
		if self.cohort_names is not None:
			sizes.add(len(self.cohort_names))

		if len(sizes) != 1:
			raise ValueError("Every house needs a label, a latitude and a longitude.")

		if len(self.labels) == 0:
			raise ValueError("There are no houses.")

		return

	def _project_to_metres(self):
		# a flat map around the centre is accurate to a fraction of a percent over a village
		east_scale = np.cos(np.radians(self.centre_latitude))
		east = np.radians(self._longitudes - self.centre_longitude) * east_scale
		north = np.radians(self._latitudes - self.centre_latitude)

		return defaults.EARTH_RADIUS_METRES * np.column_stack([east, north])

	@property
	def count(self):
		# number of houses

		return len(self.labels)

	@property
	def latitudes(self):
		# a copy, in degrees

		return self._latitudes.copy()

	@property
	def longitudes(self):
		# a copy, in degrees

		return self._longitudes.copy()

	@property
	def centre_latitude(self):
		# the average latitude, used to pick the village's sunshine

		return float(self._latitudes.mean())

	@property
	def centre_longitude(self):
		# the average longitude, used to pick the village's sunshine

		return float(self._longitudes.mean())

	def positions_metres(self):
		# (houses, 2) metres east and north of the village centre; a copy

		return self._positions_metres.copy()

	def distance_metres(self, first_houses, second_houses):
		# straight-line distance for many pairs at once, so no loop over pairs is needed
		difference = self._positions_metres[first_houses] - self._positions_metres[second_houses]

		return np.hypot(difference[:, 0], difference[:, 1])

	def span_metres(self):
		# the diagonal of the box around all houses, an upper bound on any distance between two
		extent = self._positions_metres.max(axis=0) - self._positions_metres.min(axis=0)

		return float(np.hypot(extent[0], extent[1]))
