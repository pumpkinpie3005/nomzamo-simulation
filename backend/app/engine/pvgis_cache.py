"""Keeps downloaded PVGIS files on disk so runs and tests never need the internet (rule 9)."""

import os
from pathlib import Path

from backend.app import defaults

DECIMALS_IN_FILE_NAME = 2  # CONVENTION: about one kilometre, finer than the PVGIS data grid


class PvgisCache:
	"""Knows where the PVGIS file for a location lives, and reads and writes it."""

	def __init__(self, directory=defaults.CACHE_DIRECTORY):
		# the folder is created on the first write, so making a cache never touches the disk
		self._directory = Path(directory)

		return

	def path_for(self, latitude_degrees, longitude_degrees):
		# one file per rounded location, so two houses a few metres apart share a download
		latitude = f"{latitude_degrees:.{DECIMALS_IN_FILE_NAME}f}"
		longitude = f"{longitude_degrees:.{DECIMALS_IN_FILE_NAME}f}"

		return self._directory / f"pvgis_{latitude}_{longitude}.json"

	def contains(self, latitude_degrees, longitude_degrees):
		# true when a download for this location is already on disk

		return self.path_for(latitude_degrees, longitude_degrees).is_file()

	def read_text(self, latitude_degrees, longitude_degrees):
		# the saved file as text; the caller checks `contains` first

		return self.path_for(latitude_degrees, longitude_degrees).read_text(encoding="utf-8")

	def write_text(self, latitude_degrees, longitude_degrees, text):
		# written to a temporary file then renamed, so a stopped download never leaves half a file
		path = self.path_for(latitude_degrees, longitude_degrees)
		path.parent.mkdir(parents=True, exist_ok=True)
		temporary = path.with_suffix(".tmp")
		temporary.write_text(text, encoding="utf-8")
		os.replace(temporary, path)

		return path
