"""Checks the PVGIS downloader with a fake fetcher, so no test goes online."""

import urllib.parse

import pytest

from backend.app import defaults
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.engine.pvgis_downloader import PvgisDownloader, UrlTextFetcher
from backend.tests.pvgis_samples import pvgis_json

GOOD_TEXT = pvgis_json({2019: 1.0}, [(1, 1)])


class FakeFetcher:
	# remembers the addresses asked for and answers with fixed text

	def __init__(self, answer):
		self.answer = answer
		self.urls = []

	def __call__(self, url):
		self.urls.append(url)

		return self.answer


def query_of(url):
	return {
		key: values[0]
		for key, values in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).items()
	}


def test_the_request_asks_for_hourly_json_for_one_kilowatt_at_the_location():
	url = PvgisDownloader(PvgisCache("unused"), FakeFetcher("")).request_url(-26.53, 29.98)
	query = query_of(url)

	assert url.startswith(defaults.PVGIS_BASE_URL)
	assert query["lat"] == "-26.53" and query["lon"] == "29.98"
	assert query["outputformat"] == "json" and query["pvcalculation"] == "1"
	assert query["peakpower"] == str(defaults.PVGIS_PEAK_POWER_KILOWATTS)
	assert query["startyear"] == str(defaults.PVGIS_START_YEAR)
	assert query["endyear"] == str(defaults.PVGIS_END_YEAR)


def test_good_data_is_saved_in_the_cache_under_the_location(tmp_path):
	cache = PvgisCache(tmp_path)
	fetcher = FakeFetcher(GOOD_TEXT)
	path = PvgisDownloader(cache, fetcher).download(-26.53, 29.98)

	assert path == cache.path_for(-26.53, 29.98)
	assert cache.read_text(-26.53, 29.98) == GOOD_TEXT
	assert len(fetcher.urls) == 1


def test_an_answer_that_is_not_pvgis_data_is_refused_and_not_saved(tmp_path):
	cache = PvgisCache(tmp_path)

	with pytest.raises(ValueError, match="not PVGIS hourly JSON"):
		PvgisDownloader(cache, FakeFetcher("<html>maintenance</html>")).download(-26.53, 29.98)

	assert not cache.contains(-26.53, 29.98)


def test_a_failed_download_leaves_an_older_good_file_alone(tmp_path):
	cache = PvgisCache(tmp_path)
	cache.write_text(-26.53, 29.98, GOOD_TEXT)

	with pytest.raises(ValueError):
		PvgisDownloader(cache, FakeFetcher("oops")).download(-26.53, 29.98)

	assert cache.read_text(-26.53, 29.98) == GOOD_TEXT


def test_the_real_fetcher_turns_a_network_failure_into_a_plain_message():
	# port 1 on this machine refuses connections at once, so this never leaves the computer
	with pytest.raises(ValueError, match="Could not download solar data"):
		UrlTextFetcher(timeout_seconds=2)("http://127.0.0.1:1/seriescalc")
