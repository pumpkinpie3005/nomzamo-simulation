"""A small valid study request for the service and API tests: four houses near Ermelo, two cohorts, two days."""

import datetime

from backend.app.services.study_request import StudyRequest

COHORTS = [
	{
		"name": "a",
		"share_percent": 50,
		"pv_rated_peak_watts": 50,
		"battery_capacity_watt_hours": 90,
	},
	{
		"name": "b",
		"share_percent": 50,
		"pv_rated_peak_watts": 50,
		"battery_capacity_watt_hours": 90,
	},
]
HOUSES = [
	{
		"label": f"h{n}",
		"latitude": -26.53 + 0.0002 * (n // 2),
		"longitude": 29.98 + 0.0002 * (n % 2),
	}
	for n in range(4)
]


def request_data(**changes):
	# plain data, as the web page would send it
	data = {
		"project": "Nomzamo",
		"run_name": "first look",
		"settings": {
			"community_name": "Nomzamo",
			"house_count": 4,
			"cohorts": COHORTS,
			"start_date": datetime.date(2026, 1, 1).isoformat(),
			"day_count": 2,
		},
		"houses": HOUSES,
		"layouts": [{"name": "star", "kind": "star"}, {"name": "chain", "kind": "chain"}],
	}

	return {**data, **changes}


def study_request(**changes):
	return StudyRequest(**request_data(**changes))
