"""Checks that uploaded demand plugs into the engine like synthetic demand (assumption B2)."""

import datetime

import numpy as np
import pandas as pd
import pytest

from backend.app.engine.cohort_population_builder import CohortPopulationBuilder
from backend.app.engine.cohort_specification import CohortSpecification
from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_profile_source import DemandProfileSource
from backend.app.engine.time_axis import TimeAxis
from backend.app.engine.uploaded_demand_source import UploadedDemandSource
from backend.app.engine.uploaded_demand_table import UploadedDemandTable

START = datetime.date(2025, 3, 1)


def make_population(house_count):
	cohort = CohortSpecification(
		name="All", share_percent=100.0, pv_rated_peak_watts=60.0, battery_capacity_watt_hours=90.0
	)

	return CohortPopulationBuilder().build([cohort], house_count=house_count, seed=1)


def make_source(day_count=3, house_count=2):
	# hour h of house j holds the number h + 1000 * j, so every value is recognisable
	hours = np.arange(day_count * 24)[:, None] + 1000.0 * np.arange(house_count)[None, :]
	index = pd.date_range("2025-03-01 00:00", periods=day_count * 24, freq="h")
	frame = pd.DataFrame(hours / 10.0, index=index, columns=[f"h{n}" for n in range(house_count)])

	return UploadedDemandSource(UploadedDemandTable.from_wide(frame, unit="Wh"))


def test_it_follows_the_demand_source_interface_so_it_can_replace_synthetic_demand():
	assert isinstance(make_source(), DemandProfileSource)


def test_the_whole_run_returns_the_file_values_one_column_per_house():
	demand = make_source().demand_for(make_population(2), TimeAxis.for_days(START, 3))

	assert demand.shape == (72, 2)
	assert demand[5, 0] == pytest.approx(0.5)
	assert demand[5, 1] == pytest.approx(100.5)


def test_a_chunk_of_days_matches_the_same_rows_of_the_whole_run():
	axis = TimeAxis.for_days(START, 3)
	source = make_source()
	whole = source.demand_for(make_population(2), axis)

	assert (source.demand_for_days(make_population(2), axis, 1, 3) == whole[24:]).all()


def test_the_run_can_use_a_later_part_of_a_longer_file():
	source = make_source(day_count=3)
	demand = source.demand_for(make_population(2), TimeAxis.for_days(datetime.date(2025, 3, 3), 1))

	assert demand[0, 0] == pytest.approx(4.8)


def test_a_village_with_a_different_number_of_houses_than_the_file_is_refused_in_plain_words():
	with pytest.raises(DemandFileError, match="2 houses.*village has 3"):
		make_source(house_count=2).demand_for(make_population(3), TimeAxis.for_days(START, 1))


def test_a_run_longer_than_the_file_is_refused_with_the_first_missing_hour():
	with pytest.raises(DemandFileError, match="2025-03-04 00:00"):
		make_source(day_count=3).demand_for(make_population(2), TimeAxis.for_days(START, 4))


def test_the_returned_demand_is_not_the_files_own_memory():
	source = make_source()
	axis = TimeAxis.for_days(START, 1)
	source.demand_for(make_population(2), axis)[:] = 0.0

	assert source.demand_for(make_population(2), axis)[5, 0] == pytest.approx(0.5)
