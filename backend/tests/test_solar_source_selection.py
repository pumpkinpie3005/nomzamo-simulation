"""Checks that measured data is preferred and that the calculated curve is the clear fallback."""

import datetime

import numpy as np
import pytest

from backend.app.engine.cached_pvgis_solar_source import (
	CachedPvgisSolarSource,
	SolarDataMissingError,
)
from backend.app.engine.clear_sky_solar_source import ClearSkySolarSource
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.engine.solar_source_selection import choose_solar_source
from backend.app.engine.time_axis import TimeAxis
from backend.tests.pvgis_samples import pvgis_json

NEW_YEAR_DAY = TimeAxis.for_days(datetime.date(2025, 1, 1), 1)
SAVED_DAYS = [(12, 31), (1, 1)]


def test_a_saved_pvgis_file_gives_a_source_that_follows_it(tmp_path):
	cache = PvgisCache(tmp_path)
	cache.write_text(-26.53, 29.98, pvgis_json({2019: 1.0}, SAVED_DAYS))
	source = CachedPvgisSolarSource.from_cache(cache, -26.53, 29.98)

	assert source.hourly_factors(NEW_YEAR_DAY)[12] == pytest.approx(0.8)
	assert "PVGIS" in source.label


def test_a_missing_file_gives_a_plain_message_naming_the_location(tmp_path):
	with pytest.raises(SolarDataMissingError, match="-26.53, 29.98"):
		CachedPvgisSolarSource.from_cache(PvgisCache(tmp_path), -26.53, 29.98)


def test_the_chooser_prefers_measured_data_when_it_is_saved(tmp_path):
	cache = PvgisCache(tmp_path)
	cache.write_text(-26.53, 29.98, pvgis_json({2019: 1.0}, SAVED_DAYS))

	assert isinstance(choose_solar_source(cache, -26.53, 29.98), CachedPvgisSolarSource)


def test_the_chooser_falls_back_to_the_labelled_clear_sky_curve(tmp_path):
	source = choose_solar_source(PvgisCache(tmp_path), -26.53, 29.98)

	assert isinstance(source, ClearSkySolarSource)
	assert "calculated" in source.label


def test_the_chooser_does_not_hide_a_broken_saved_file(tmp_path):
	cache = PvgisCache(tmp_path)
	cache.write_text(-26.53, 29.98, "not json")

	with pytest.raises(ValueError, match="not PVGIS hourly JSON"):
		choose_solar_source(cache, -26.53, 29.98)


def test_both_kinds_of_source_fit_the_engine_in_the_same_shape(tmp_path):
	cache = PvgisCache(tmp_path)
	cache.write_text(-26.53, 29.98, pvgis_json({2019: 1.0}, SAVED_DAYS))
	measured = choose_solar_source(cache, -26.53, 29.98).solar_for(3, NEW_YEAR_DAY)
	calculated = choose_solar_source(PvgisCache(tmp_path / "empty"), -26.53, 29.98).solar_for(
		3, NEW_YEAR_DAY
	)

	assert measured.shape == calculated.shape == (24, 3)
	assert np.all(measured >= 0) and np.all(calculated >= 0)
