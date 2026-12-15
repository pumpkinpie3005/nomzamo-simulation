"""Layout: the shortest cable network that joins every house (D2)."""

from backend.app import defaults
from backend.app.engine.layout_builder import LayoutBuilder
from backend.app.engine.minimum_spanning_links import MinimumSpanningLinks


class TreeLayoutBuilder(LayoutBuilder):
	"""Least cable and so least cost, but long paths to the root for some houses."""

	def __init__(self, assembler, spanning_links=None):
		# the link finder is separate so it can be tested on its own
		super().__init__(assembler)
		self._spanning_links = spanning_links or MinimumSpanningLinks()

		return

	def build(self, locations, cable_name=defaults.DEFAULT_LAYOUT_CABLE_NAME):
		# rooted at the house nearest the middle, which keeps the longest path short
		self.require_houses(locations, 2)
		positions = locations.positions_metres()
		first, second = self._spanning_links.links(positions)
		root = self.house_nearest_centre(positions)

		return self._assembler.assemble(first, second, positions, root, locations.count, cable_name)
