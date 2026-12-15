"""Checks that settings errors are turned into plain English for the settings screen."""

import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from backend.app.engine.settings_messages import plain_problems


class Item(BaseModel):
	model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

	share_percent: float = Field(gt=0, le=100)


class Example(BaseModel):
	model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

	house_count: int = Field(ge=1)
	name: str = Field(min_length=1)
	items: tuple[Item, ...] = Field(min_length=1)
	fraction: float = Field(default=0.5, lt=1)

	@field_validator("name")
	@classmethod
	def name_must_not_be_secret(cls, value):
		if value == "secret":
			raise ValueError("That name is reserved, please choose another.")

		return value


def problems_for(**settings):
	valid = {"house_count": 5, "name": "village", "items": [{"share_percent": 50}]}
	valid.update(settings)
	with pytest.raises(ValidationError) as caught:
		Example(**valid)

	return plain_problems(caught.value)


def test_a_value_below_the_minimum_says_what_the_minimum_is():
	assert problems_for(house_count=0) == ["House count must be at least 1."]


def test_a_value_above_the_maximum_says_what_the_maximum_is():
	assert problems_for(items=[{"share_percent": 120}]) == [
		"Items, item 1, share percent must be at most 100."
	]


def test_a_value_that_must_be_above_a_limit_says_so():
	assert problems_for(items=[{"share_percent": 0}]) == [
		"Items, item 1, share percent must be above 0."
	]


def test_a_value_that_must_be_below_a_limit_says_so():
	assert problems_for(fraction=1.5) == ["Fraction must be below 1."]


def test_an_empty_text_says_it_cannot_be_empty():
	assert problems_for(name="   ") == ["Name cannot be empty."]


def test_an_empty_list_says_how_many_entries_are_needed():
	assert problems_for(items=[]) == ["Items needs at least 1 entry."]


def test_a_missing_setting_says_it_is_required():
	with pytest.raises(ValidationError) as caught:
		Example(name="village", items=[{"share_percent": 50}])

	assert plain_problems(caught.value) == ["House count is required."]


def test_text_where_a_whole_number_is_needed_is_explained():
	assert problems_for(house_count="many") == ["House count must be a whole number."]


def test_text_where_a_number_is_needed_is_explained():
	assert problems_for(fraction="half") == ["Fraction must be a number."]


def test_an_unknown_setting_is_named():
	assert problems_for(colour="blue") == ["Colour is not a setting this tool knows."]


def test_our_own_messages_are_passed_through_without_technical_prefixes():
	assert problems_for(name="secret") == ["That name is reserved, please choose another."]


def test_several_problems_are_all_reported():
	assert len(problems_for(house_count=0, name="")) == 2
