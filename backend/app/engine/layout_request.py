"""One layout the engineer wants compared: a name, a kind and, when needed, its own cables or groups (T27e, D2)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app import defaults

LAYOUT_KINDS = ("star", "chain", "ring", "tree", "cluster", "drawn")


class LayoutRequest(BaseModel):
	"""Plain settings, so a request can arrive from the web and be saved with the run."""

	model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

	name: str = Field(min_length=1)
	kind: Literal["star", "chain", "ring", "tree", "cluster", "drawn"]
	cable_name: str = defaults.DEFAULT_LAYOUT_CABLE_NAME
	links: tuple[tuple[int, int], ...] | None = (
		None  # a drawn layout: pairs of house numbers from 0
	)
	cluster_labels: tuple[str, ...] | None = (
		None  # a cluster layout; cohort names are used when absent
	)

	@model_validator(mode="after")
	def _drawn_needs_links(self):
		# a drawn layout without cables has nothing to build
		if self.kind == "drawn" and not self.links:
			raise ValueError("A drawn layout needs at least one cable (a pair of house numbers).")

		return self
