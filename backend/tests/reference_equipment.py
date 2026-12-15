"""Reference equipment shared by the tests.

Reference battery: 100 Wh, usable between 20% and 100%, 90% efficient each way,
charge limit 50 W, discharge limit 100 W, starting half full (50 Wh), one hour steps.
"""

from backend.app.engine.battery_fleet import BatteryFleet


def reference_battery(**changes):
	# one 100 Wh battery; tests override only what they are checking
	settings = {
		"capacity_watt_hours": [100.0],
		"charge_efficiency": 0.9,
		"discharge_efficiency": 0.9,
		"min_state_of_charge_fraction": 0.2,
		"max_state_of_charge_fraction": 1.0,
		"max_charge_power_watts": 50.0,
		"max_discharge_power_watts": 100.0,
		"starting_state_of_charge_fraction": 0.5,
		"step_hours": 1.0,
	}
	settings.update(changes)

	return BatteryFleet(**settings)
