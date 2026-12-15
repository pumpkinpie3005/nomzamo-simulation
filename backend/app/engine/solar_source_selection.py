"""Picks the best solar source available for a location (assumption C1)."""

from backend.app.engine.cached_pvgis_solar_source import (
	CachedPvgisSolarSource,
	SolarDataMissingError,
)
from backend.app.engine.clear_sky_solar_source import ClearSkySolarSource


def choose_solar_source(cache, latitude_degrees, longitude_degrees):
	# measured data when it is saved, otherwise the calculated curve; the source's label says which
	try:
		return CachedPvgisSolarSource.from_cache(cache, latitude_degrees, longitude_degrees)
	except SolarDataMissingError:
		return ClearSkySolarSource.from_defaults_at(latitude_degrees, longitude_degrees)
