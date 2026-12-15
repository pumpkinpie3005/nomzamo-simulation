"""Calculated clear-sky sunshine from the village position (assumptions C1 and C9)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.solar_profile_source import SolarProfileSource

HALF_HOUR = np.timedelta64(30, "m")  # CONVENTION: an hour's value is the sun at its middle (A4)
HAURWITZ_PEAK_WATTS_PER_SQUARE_METRE = 1098.0  # SOURCE: Haurwitz clear-sky model
HAURWITZ_EXTINCTION = 0.057  # SOURCE: Haurwitz clear-sky model
STANDARD_TEST_WATTS_PER_SQUARE_METRE = 1000.0  # SOURCE: panels are rated at 1000 W per m2
MINUTES_PER_DEGREE_OF_LONGITUDE = 4.0  # CONVENTION: the sun moves 15 degrees an hour


class ClearSkySolarSource(SolarProfileSource):
	"""Used when no measured solar data is cached for the village."""

	label = "clear-sky (calculated, not measured)"

	def __init__(self, latitude_degrees, longitude_degrees, output_fraction):
		# a place off the globe or a fraction above 1 would give nonsense, so refuse it here
		if not -90 <= latitude_degrees <= 90:
			raise ValueError("Latitude must be between -90 and 90 degrees.")

		if not -180 <= longitude_degrees <= 180:
			raise ValueError("Longitude must be between -180 and 180 degrees.")

		if not 0 < output_fraction <= 1:
			raise ValueError("The output fraction must be above 0 and at most 1.")

		self._latitude_radians = np.radians(latitude_degrees)
		self._longitude_degrees = longitude_degrees
		self._output_fraction = output_fraction

		return

	@classmethod
	def from_defaults(cls):
		# the village position and output fraction are placeholders in defaults.py

		return cls(
			defaults.VILLAGE_LATITUDE_DEGREES,
			defaults.VILLAGE_LONGITUDE_DEGREES,
			defaults.CLEAR_SKY_OUTPUT_FRACTION,
		)

	@classmethod
	def from_defaults_at(cls, latitude_degrees, longitude_degrees):
		# a given location with the default output fraction

		return cls(latitude_degrees, longitude_degrees, defaults.CLEAR_SKY_OUTPUT_FRACTION)

	def hourly_factors(self, time_axis):
		# watts per watt of panel for each hour, from the sun's height at the middle of the hour
		middle_of_hour = time_axis.timestamps.tz_convert("UTC").tz_localize(None) + HALF_HOUR
		sun_height_sine = self._sine_of_sun_height(middle_of_hour)
		sunny = np.maximum(sun_height_sine, 0.0)  # below the horizon there is no direct light

		return self._output_fraction * self._haurwitz(sunny) / STANDARD_TEST_WATTS_PER_SQUARE_METRE

	def _sine_of_sun_height(self, utc_times):
		# standard solar geometry: depends on the latitude, the day of the year and the hour angle
		day_angle = 2 * np.pi * (np.asarray(utc_times.day_of_year) - 1) / 365.0
		declination = self._declination(day_angle)
		hour_angle = self._hour_angle(utc_times, day_angle)

		return np.sin(self._latitude_radians) * np.sin(declination) + (
			np.cos(self._latitude_radians) * np.cos(declination) * np.cos(hour_angle)
		)

	@staticmethod
	def _declination(day_angle):
		# how far north or south of the equator the sun is overhead (Spencer's series)

		return (
			0.006918
			- 0.399912 * np.cos(day_angle)
			+ 0.070257 * np.sin(day_angle)
			- 0.006758 * np.cos(2 * day_angle)
			+ 0.000907 * np.sin(2 * day_angle)
			- 0.002697 * np.cos(3 * day_angle)
			+ 0.00148 * np.sin(3 * day_angle)
		)

	def _hour_angle(self, utc_times, day_angle):
		# how far the sun is from its highest point, from clock time, longitude and the equation of time
		equation_of_time_minutes = 229.18 * (
			0.000075
			+ 0.001868 * np.cos(day_angle)
			- 0.032077 * np.sin(day_angle)
			- 0.014615 * np.cos(2 * day_angle)
			- 0.04089 * np.sin(2 * day_angle)
		)
		utc_minutes = np.asarray(utc_times.hour) * 60.0 + np.asarray(utc_times.minute)
		solar_minutes = (
			utc_minutes
			+ MINUTES_PER_DEGREE_OF_LONGITUDE * self._longitude_degrees
			+ equation_of_time_minutes
		)

		return np.radians((solar_minutes / 4.0) - 180.0)

	@staticmethod
	def _haurwitz(sine_of_sun_height):
		# clear-sky light on a flat surface (W per m2); exactly zero when the sun is down
		safe_sine = np.where(sine_of_sun_height > 0, sine_of_sun_height, 1.0)
		light = (
			HAURWITZ_PEAK_WATTS_PER_SQUARE_METRE
			* safe_sine
			* np.exp(-HAURWITZ_EXTINCTION / safe_sine)
		)

		return np.where(sine_of_sun_height > 0, light, 0.0)
