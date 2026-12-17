"""Builds the networks that were asked for, one builder per kind of layout (T27e, D2)."""

from backend.app.engine.chain_layout_builder import ChainLayoutBuilder
from backend.app.engine.cluster_layout_builder import ClusterLayoutBuilder
from backend.app.engine.ring_layout_builder import RingLayoutBuilder
from backend.app.engine.star_layout_builder import StarLayoutBuilder
from backend.app.engine.tree_layout_builder import TreeLayoutBuilder
from backend.app.engine.user_drawn_layout_builder import UserDrawnLayoutBuilder


class LayoutFactory:
	"""Turns layout requests and house locations into rooted networks, keyed by the request's name."""

	def __init__(self, assembler):
		# the assembler is shared, so every layout is priced with the same catalogue and route factor
		self._assembler = assembler

		return

	def build_all(self, requests, locations):
		# names must be different, because the ranking refers to a layout by its name
		names = [request.name for request in requests]
		repeated = sorted({name for name in names if names.count(name) > 1})
		if repeated:
			raise ValueError(
				f"Two layouts are both called '{repeated[0]}'. Give each layout its own name."
			)

		return {request.name: self._build(request, locations) for request in requests}

	def _build(self, request, locations):
		# one builder per request, then the network it lays
		builder = self._builder_for(request, locations)

		return builder.build(locations, request.cable_name)

	def _builder_for(self, request, locations):
		# plain kinds need nothing extra; cluster and drawn layouts carry their own information
		kind = request.kind
		if kind == "cluster":
			return ClusterLayoutBuilder(self._assembler, self._labels_for(request, locations))

		if kind == "drawn":
			firsts, seconds = zip(*request.links, strict=True)

			return UserDrawnLayoutBuilder(self._assembler, firsts, seconds)

		return {
			"star": StarLayoutBuilder,
			"chain": ChainLayoutBuilder,
			"ring": RingLayoutBuilder,
			"tree": TreeLayoutBuilder,
		}[kind](self._assembler)

	@staticmethod
	def _labels_for(request, locations):
		# the engineer's own groups, or else the cohort of each house, which is how the paper's villages are grouped
		labels = request.cluster_labels or locations.cohort_names
		if labels is None:
			raise ValueError(
				f"The cluster layout '{request.name}' needs a group for every house: give cluster labels or cohort names in the locations file."
			)

		return labels
