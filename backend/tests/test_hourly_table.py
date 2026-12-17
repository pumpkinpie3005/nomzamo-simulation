"""Checks the hourly table shown in the Excel report: units, net and which houses it can show."""

import datetime

import numpy as np
import pytest

from backend.app.engine.dispatch_result import FLOW_SERIES, STATE_SERIES, DispatchResult
from backend.app.engine.time_axis import TimeAxis
from backend.app.reporting.hourly_table import NET_COLUMN, HourlyTable

AXIS = TimeAxis(datetime.date(2025, 1, 1), hour_count=2)


def one_hour(demand, sun):
	# two houses; each one's demand is served by its sun, and anything left over is curtailed
	values = {name: np.zeros(2) for name in FLOW_SERIES + STATE_SERIES}
	served = np.minimum(demand, sun)
	values["demand_watt_hours"] = np.array(demand, dtype=float)
	values["pv_generation_watt_hours"] = np.array(sun, dtype=float)
	values["demand_served_watt_hours"] = served
	values["unmet_demand_watt_hours"] = np.array(demand, dtype=float) - served
	values["curtailment_watt_hours"] = np.array(sun, dtype=float) - served
	values["stored_watt_hours"] = np.array([100.0, 300.0])

	return values


def hand_dispatch(recorded=(1,)):
	# hour 0: house 0 needs 500 Wh and has 200 Wh of sun; house 1 needs 100 Wh and has 400 Wh
	# hour 1: both houses need 50 Wh and have no sun
	dispatch = DispatchResult(2, 2, recorded_house_indices=recorded)
	dispatch.record_hour(0, one_hour([500, 100], [200, 400]))
	dispatch.record_hour(1, one_hour([50, 50], [0, 0]))

	return dispatch


def test_a_house_table_is_in_kwh_with_net_as_generation_minus_demand():
	table = HourlyTable(AXIS).for_house(hand_dispatch(), house_index=1)

	assert table["Demand (kWh)"].tolist() == [0.1, 0.05]
	assert table["PV generation (kWh)"].tolist() == [0.4, 0.0]
	assert table[NET_COLUMN].tolist() == pytest.approx([0.3, -0.05])
	assert table["Curtailed PV (kWh)"].tolist() == pytest.approx([0.3, 0.0])
	assert table["Stored in battery at end of hour (kWh)"].tolist() == [0.3, 0.3]


def test_net_is_generation_minus_demand_in_every_row():
	table = HourlyTable(AXIS).for_village(hand_dispatch())
	expected = table["PV generation (kWh)"] - table["Demand (kWh)"]

	assert table[NET_COLUMN].tolist() == expected.tolist()


def test_the_village_table_adds_every_house_even_when_only_one_was_recorded():
	table = HourlyTable(AXIS).for_village(hand_dispatch(recorded=(1,)))

	assert table["Demand (kWh)"].tolist() == [0.6, 0.1]
	assert table["PV generation (kWh)"].tolist() == [0.6, 0.0]
	assert table["Unmet demand (kWh)"].tolist() == pytest.approx([0.3, 0.1])
	assert table["Stored in battery at end of hour (kWh)"].tolist() == [0.4, 0.4]


def test_rows_carry_the_local_time_and_columns_come_in_a_readable_order():
	table = HourlyTable(AXIS).for_village(hand_dispatch())

	assert table["Date and hour"].tolist() == ["2025-01-01 00:00", "2025-01-01 01:00"]
	assert table["Hour of day"].tolist() == [0, 1]
	assert list(table.columns)[:5] == [
		"Date and hour",
		"Hour of day",
		"Demand (kWh)",
		"PV generation (kWh)",
		NET_COLUMN,
	]


def test_a_house_that_was_not_recorded_is_refused_with_its_number():
	with pytest.raises(ValueError, match="House 0 was not recorded"):
		HourlyTable(AXIS).for_house(hand_dispatch(recorded=(1,)), house_index=0)


def test_the_first_recorded_house_is_found_by_its_number_not_its_position():
	table = HourlyTable(AXIS).for_house(hand_dispatch(recorded=(0, 1)), house_index=0)

	assert table["Demand (kWh)"].tolist() == [0.5, 0.05]
