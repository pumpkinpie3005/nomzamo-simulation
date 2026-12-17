"""The hourly time axis of a simulation (assumptions A1 and A4)."""

from functools import cached_property

import numpy as np
import pandas as pd

from backend.app import defaults


class TimeAxis:
	"""Knows the hours of a run, their dates and the hour of the day. Nothing else."""

	def __init__(
		self, start_date, hour_count, time_zone_name=defaults.TIME_ZONE_NAME, first_hour_offset=0
	):
		# a run must cover at least one hour or every later calculation is empty
		if hour_count < 1:
			raise ValueError("A time axis needs at least one hour.")

		if first_hour_offset < 0:
			raise ValueError("A run cannot start before its first day.")

		self.start_date = start_date
		self.hour_count = hour_count
		self.time_zone_name = time_zone_name
		self.first_hour_offset = first_hour_offset  # hours after midnight of the start date

		return

	@classmethod
	def for_days(cls, start_date, day_count, time_zone_name=defaults.TIME_ZONE_NAME):
		# whole days are the usual case, so give them a friendlier way in

		return cls(start_date, hour_count=day_count * 24, time_zone_name=time_zone_name)

	def without_first_hours(self, hour_count):
		# the same run with its first hours cut off; the end of the run stays where it was
		if hour_count < 0:
			raise ValueError("The number of hours to cut cannot be negative.")

		return TimeAxis(
			self.start_date,
			self.hour_count - hour_count,
			self.time_zone_name,
			self.first_hour_offset + hour_count,
		)

	@cached_property
	def timestamps(self):
		# one local timestamp per hour, built once because every run asks for it
		midnight = pd.Timestamp(self.start_date, tz=self.time_zone_name)
		first_hour = midnight + pd.Timedelta(hours=self.first_hour_offset)

		return pd.date_range(first_hour, periods=self.hour_count, freq="h")

	@cached_property
	def hour_of_day(self):
		# 0 to 23, read from the timestamps so a time zone with daylight saving would still be right

		return np.asarray(self.timestamps.hour)

	@cached_property
	def day_index(self):
		# 0 for the first calendar day, 1 for the next, and so on
		days_since_start = self.timestamps.normalize() - self.timestamps[0].normalize()

		return np.asarray(days_since_start.days)

	@property
	def day_count(self):
		# a partly covered last day still counts as a day

		return int(self.day_index[-1]) + 1

	def hours_in_days(self, first_day, stop_day):
		# positions of the hours that fall inside days first_day up to but not including stop_day
		if not 0 <= first_day < stop_day <= self.day_count:
			raise ValueError("Ask for days inside the run, with the first day before the last.")

		return np.flatnonzero((self.day_index >= first_day) & (self.day_index < stop_day))

	def date_of(self, hour_index):
		# calendar date of one hour, used for daily routines and reports

		return self.timestamps[hour_index].date()
