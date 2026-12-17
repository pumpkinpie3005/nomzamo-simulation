"""Whether equipment is sized once per cohort or separately for every house (assumption E2)."""

from enum import Enum


class SizingMode(str, Enum):
	"""The user's choice. Strings, so the choice can come straight from the web page."""

	COHORT = "cohort"  # one size for every house in a cohort, worked out for a typical house of it
	HOUSE = "house"  # every house gets the size it needs itself
