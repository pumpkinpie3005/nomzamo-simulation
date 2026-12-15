"""Builds small made-up PVGIS hourly JSON for tests. Nothing here is real measured data."""

import json


def sunny_watts(utc_hour, scale):
	# a bump peaking at 10:00 UTC (noon in South Africa): 800 W at the peak, zero after dark
	return scale * max(0.0, 800.0 - 100.0 * abs(utc_hour - 10))


def pvgis_json(scale_by_year, days, scale_for_day=None):
	# one hourly row, at ten past the hour like PVGIS, for each (month, day) in each year;
	# scale_for_day(month, day) can make every calendar day different so tests can tell them apart
	rows = []
	for year, scale in scale_by_year.items():
		for month, day in days:
			for hour in range(24):
				time = f"{year}{month:02d}{day:02d}:{hour:02d}10"
				day_scale = scale * (scale_for_day(month, day) if scale_for_day else 1.0)
				rows.append({"time": time, "P": sunny_watts(hour, day_scale), "G(i)": 0.0})

	return json.dumps({"inputs": {}, "outputs": {"hourly": rows}, "meta": {}})
