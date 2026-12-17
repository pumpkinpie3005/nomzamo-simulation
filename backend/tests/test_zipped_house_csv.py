"""Checks the zip of every house: one file per house, the village total, safe cleanup and a clear empty case."""

import zipfile

import pandas as pd
import pytest

from backend.app.engine.cancel_token import CancelToken, StudyCancelled
from backend.app.reporting.hourly_table import NET_COLUMN
from backend.app.reporting.zipped_house_csv import ZippedHouseCsv
from backend.tests.pipeline_examples import REQUESTS, SQUARE, pipeline, study


def table_of(archive, name):
	with archive.open(name) as handle:
		return pd.read_csv(handle)


def test_every_house_gets_its_own_file_and_the_village_file_is_added(tmp_path):
	path = ZippedHouseCsv(houses_per_pass=2).write(
		tmp_path / "x.zip", pipeline(), study(), REQUESTS
	)

	with zipfile.ZipFile(path) as archive:
		assert sorted(archive.namelist()) == [
			"house_1_hourly.csv",
			"house_2_hourly.csv",
			"house_3_hourly.csv",
			"house_4_hourly.csv",
			"village_hourly.csv",
		]


def test_the_village_demand_is_the_sum_of_the_house_files_even_when_houses_come_in_several_passes(
	tmp_path,
):
	path = ZippedHouseCsv(houses_per_pass=3).write(
		tmp_path / "x.zip", pipeline(), study(), REQUESTS
	)

	with zipfile.ZipFile(path) as archive:
		village = table_of(archive, "village_hourly.csv")["Demand (kWh)"]
		houses = [table_of(archive, f"house_{n}_hourly.csv")["Demand (kWh)"] for n in range(1, 5)]

	assert village.to_numpy() == pytest.approx(sum(houses).to_numpy())


def test_a_house_file_has_the_same_columns_as_the_excel_sheet_and_one_row_per_hour(tmp_path):
	path = ZippedHouseCsv().write(tmp_path / "x.zip", pipeline(), study(), REQUESTS)

	with zipfile.ZipFile(path) as archive:
		table = table_of(archive, "house_1_hourly.csv")

	assert list(table.columns[:2]) == ["Date and hour", "Hour of day"]
	assert NET_COLUMN in table.columns
	assert len(table) == study().time_axis.hour_count


def test_a_village_with_no_buildable_layout_gets_an_explanation_instead_of_hours(tmp_path):
	wide = [[x * 300.0, y * 300.0] for x, y in SQUARE]
	path = ZippedHouseCsv().write(tmp_path / "x.zip", pipeline(), study(wide), REQUESTS)

	with zipfile.ZipFile(path) as archive:
		assert archive.namelist() == ["README.txt"]
		assert b"No layout could be built" in archive.read("README.txt")


def test_a_stopped_export_leaves_no_file_behind(tmp_path):
	token = CancelToken()
	token.cancel()

	with pytest.raises(StudyCancelled):
		ZippedHouseCsv().write(tmp_path / "x.zip", pipeline(), study(), REQUESTS, token)

	assert list(tmp_path.iterdir()) == []


def test_a_pass_must_hold_at_least_one_house():
	with pytest.raises(ValueError, match="At least one house"):
		ZippedHouseCsv(houses_per_pass=0)


def test_house_files_are_numbered_from_one():
	assert ZippedHouseCsv.house_file_name(0) == "house_1_hourly.csv"
