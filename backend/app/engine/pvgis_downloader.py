"""Downloads PVGIS hourly data for one location and saves it in the cache (assumption C10)."""

import urllib.error
import urllib.parse
import urllib.request

from backend.app import defaults
from backend.app.engine.pvgis_typical_year import PvgisTypicalYear


class UrlTextFetcher:
	"""Reads a web address as text. Kept apart so tests can use a fake and never go online."""

	def __init__(self, timeout_seconds=defaults.PVGIS_TIMEOUT_SECONDS):
		# one slow server should not freeze a whole study
		self._timeout_seconds = timeout_seconds

		return

	def __call__(self, url):
		# plain messages, because this runs when an engineer presses "download solar data"
		try:
			with urllib.request.urlopen(url, timeout=self._timeout_seconds) as response:
				return response.read().decode("utf-8")
		except (urllib.error.URLError, TimeoutError) as problem:
			raise ValueError(f"Could not download solar data from PVGIS: {problem}") from problem


class PvgisDownloader:
	"""Builds the PVGIS request, checks what came back and only then saves it."""

	def __init__(self, cache, fetch_text=None):
		# the cache decides where files live; fetch_text is any function from a URL to text
		self._cache = cache
		self._fetch_text = fetch_text or UrlTextFetcher()

		return

	def request_url(self, latitude_degrees, longitude_degrees):
		# one kW panel, a fixed-angle system, hourly values for the years in the defaults
		query = urllib.parse.urlencode(
			{
				"lat": latitude_degrees,
				"lon": longitude_degrees,
				"startyear": defaults.PVGIS_START_YEAR,
				"endyear": defaults.PVGIS_END_YEAR,
				"pvcalculation": 1,
				"peakpower": defaults.PVGIS_PEAK_POWER_KILOWATTS,
				"loss": defaults.PVGIS_SYSTEM_LOSS_PERCENT,
				"optimalangles": int(defaults.PVGIS_USE_OPTIMAL_ANGLES),
				"outputformat": "json",
			}
		)

		return f"{defaults.PVGIS_BASE_URL}?{query}"

	def download(self, latitude_degrees, longitude_degrees):
		# an answer that is not PVGIS data is refused before it can poison the cache
		text = self._fetch_text(self.request_url(latitude_degrees, longitude_degrees))
		PvgisTypicalYear.from_json_text(text)

		return self._cache.write_text(latitude_degrees, longitude_degrees, text)
