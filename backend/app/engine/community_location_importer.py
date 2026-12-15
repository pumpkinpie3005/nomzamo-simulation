"""Reads a file with one row per house into HouseLocations (assumptions B7 and E4)."""

import numpy as np
import pandas as pd

from backend.app import defaults
from backend.app.engine.house_locations import HouseLocations
from backend.app.engine.location_file_error import LocationFileError
from backend.app.engine.tabular_file_reader import TabularFileReader


class CommunityLocationImporter:
	"""Finds the columns by header, checks every row, and reports all problems together."""

	def __init__(self):
		# the shared loader raises location errors, so the screen shows 'location file'
		self._cells = TabularFileReader(LocationFileError)

		return

	def read(self, path, known_cohort_names=None, expected_house_count=None):
		# nothing is returned unless every check passes, so a half-read village never reaches a study
		frame = self._cells.load(path)
		columns = self._find_columns(frame)
		labels = self._labels(frame, columns["house"])
		latitudes, longitudes = self._coordinates(frame, columns)
		cohorts = self._cohorts(frame, columns["cohort"], known_cohort_names)
		problems = self._whole_file_problems(labels, latitudes, longitudes, expected_house_count)
		if problems:
			raise LocationFileError(problems)

		return HouseLocations(labels, latitudes, longitudes, cohorts)

	@staticmethod
	def _find_columns(frame):
		# header names are matched ignoring capitals and spaces; latitude and longitude are required
		by_name = {str(name).strip().lower().replace(" ", "_"): name for name in frame.columns}

		def first_of(accepted):
			return next((by_name[name] for name in accepted if name in by_name), None)

		columns = {
			"house": first_of(defaults.UPLOAD_HOUSE_COLUMN_NAMES),
			"latitude": first_of(defaults.LOCATION_LATITUDE_COLUMN_NAMES),
			"longitude": first_of(defaults.LOCATION_LONGITUDE_COLUMN_NAMES),
			"cohort": first_of(defaults.LOCATION_COHORT_COLUMN_NAMES),
		}
		missing = [name for name in ("latitude", "longitude") if columns[name] is None]
		if missing:
			raise LocationFileError([f"The file has no {name} column." for name in missing])

		return columns

	@staticmethod
	def _labels(frame, house_column):
		# houses without an id column are numbered in row order, which is how the village pairs them
		if house_column is None:
			return [f"House {number + 1}" for number in range(len(frame))]

		return [str(value).strip() for value in frame[house_column]]

	def _coordinates(self, frame, columns):
		# blank, text or impossible values are listed by row before anything is built
		problems = []
		values = {}
		for name, limit in (("latitude", 90.0), ("longitude", 180.0)):
			numbers = pd.to_numeric(frame[columns[name]], errors="coerce").to_numpy(dtype=float)
			problems += self._coordinate_problems(name, numbers, limit)
			values[name] = numbers

		if problems:
			raise LocationFileError(problems)

		return values["latitude"], values["longitude"]

	@staticmethod
	def _coordinate_problems(name, numbers, limit):
		# row 1 is the header, so the first house is row 2
		problems = []
		for index in np.flatnonzero(np.isnan(numbers)):
			problems.append(f"Row {index + 2} has no number for {name}.")

		for index in np.flatnonzero(np.abs(numbers) > limit):
			problems.append(
				f"Row {index + 2}: {name} {numbers[index]:g} is outside -{limit:g} to {limit:g}. "
				"Are latitude and longitude swapped?"
			)

		return problems

	@staticmethod
	def _cohorts(frame, cohort_column, known_cohort_names):
		# optional; when the known names are given, every house must name one of them
		if cohort_column is None:
			return None

		names = [str(value).strip() for value in frame[cohort_column]]
		if known_cohort_names is not None:
			known = set(known_cohort_names)
			problems = [
				f"Row {index + 2} has the cohort '{name}', which is not one of: {', '.join(sorted(known))}."
				for index, name in enumerate(names)
				if name not in known
			]
			if problems:
				raise LocationFileError(problems)

		return names

	def _whole_file_problems(self, labels, latitudes, longitudes, expected_house_count):
		# checks that need every row at once: repeated ids, shared positions, size and spread
		problems = []
		repeated = [label for label, count in pd.Series(labels).value_counts().items() if count > 1]
		problems += [f"The house id {label} appears twice." for label in repeated]
		problems += self._same_position_problems(labels, latitudes, longitudes)
		if expected_house_count is not None and len(labels) != expected_house_count:
			problems.append(
				f"The file has {len(labels)} houses but the study has {expected_house_count}."
			)

		if not problems:
			problems += self._spread_problems(labels, latitudes, longitudes)

		return problems

	@staticmethod
	def _same_position_problems(labels, latitudes, longitudes):
		# two houses on exactly one spot is almost always a copy-and-paste mistake
		frame = pd.DataFrame({"label": labels, "lat": latitudes, "lon": longitudes})
		shared = frame[frame.duplicated(["lat", "lon"], keep=False)]

		return [
			f"Houses {', '.join(group['label'])} have the same position."
			for _, group in shared.groupby(["lat", "lon"])
		]

	@staticmethod
	def _spread_problems(labels, latitudes, longitudes):
		# a village wider than the limit is far more likely a typing error than a real village
		span = HouseLocations(labels, latitudes, longitudes).span_metres()
		if span <= defaults.MAX_VILLAGE_SPAN_METRES:
			return []

		limit_km = defaults.MAX_VILLAGE_SPAN_METRES / 1000

		return [
			f"The houses are spread over {span / 1000:.1f} km, more than {limit_km:g} km. Check for a typing error."
		]
