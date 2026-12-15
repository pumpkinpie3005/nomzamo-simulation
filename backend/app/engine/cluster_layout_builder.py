"""Layout: a small tree inside each cluster of houses, and the clusters bridged to each other (D2)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.layout_builder import LayoutBuilder
from backend.app.engine.minimum_spanning_links import MinimumSpanningLinks


class ClusterLayoutBuilder(LayoutBuilder):
	"""Follows how a village really grows: groups of nearby houses, with a few long cables between groups."""

	def __init__(self, assembler, cluster_labels, spanning_links=None):
		# the labels are the user's own grouping (a street, a cohort), one per house in file order
		super().__init__(assembler)
		self._cluster_labels = np.asarray(cluster_labels)
		self._spanning_links = spanning_links or MinimumSpanningLinks()

		return

	def build(self, locations, cable_name=defaults.DEFAULT_LAYOUT_CABLE_NAME):
		# each cluster is its own tree; the cluster hubs are then joined by a tree of bridges
		self.require_houses(locations, 2)
		self._check_labels(locations.count)
		positions = locations.positions_metres()
		groups = self._groups(positions)
		inside = [self._links_inside(positions, members) for members in groups]
		hubs = np.array([self._hub_of(positions, members) for members in groups])
		bridges = self._links_between(positions, hubs)
		first = np.concatenate([pair[0] for pair in inside] + [bridges[0]])
		second = np.concatenate([pair[1] for pair in inside] + [bridges[1]])
		root = self.house_nearest_centre(positions)

		return self._assembler.assemble(first, second, positions, root, locations.count, cable_name)

	def _check_labels(self, house_count):
		# a missing label would silently drop a house from every cluster
		if self._cluster_labels.size != house_count:
			raise ValueError(
				f"There are {self._cluster_labels.size} cluster labels for {house_count} houses; each house needs one."
			)

		return

	def _groups(self, positions):
		# the houses of each cluster, found in one sort rather than one scan per cluster
		_, cluster_of_house = np.unique(self._cluster_labels, return_inverse=True)
		order = np.argsort(cluster_of_house, kind="stable")
		cut_points = np.flatnonzero(np.diff(cluster_of_house[order])) + 1

		return np.split(order, cut_points)

	def _links_inside(self, positions, members):
		# a cluster of one house has no cable of its own, and the tree's numbers are local to the cluster
		if members.size < 2:
			return np.empty(0, dtype=int), np.empty(0, dtype=int)
		first, second = self._spanning_links.links(positions[members])

		return members[first], members[second]

	def _links_between(self, positions, hubs):
		# the hubs are joined like houses are; one cluster needs no bridge
		if hubs.size < 2:
			return np.empty(0, dtype=int), np.empty(0, dtype=int)
		first, second = self._spanning_links.links(positions[hubs])

		return hubs[first], hubs[second]

	@staticmethod
	def _hub_of(positions, members):
		# the house nearest the cluster's own middle is the cluster's meeting point
		middle = positions[members].mean(axis=0)
		distances = np.linalg.norm(positions[members] - middle, axis=1)

		return members[int(np.argmin(distances))]
