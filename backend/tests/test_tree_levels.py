"""Checks that a parent list is sorted into levels from the root, and bad lists are refused."""

import numpy as np
import pytest

from backend.app.engine.tree_levels import TreeLevels


def test_the_levels_list_the_nodes_at_each_distance_from_the_root():
	levels = TreeLevels(np.array([-1, 0, 0, 1, 1, 2]))

	assert levels.root == 0
	assert [level.tolist() for level in levels.levels] == [[0], [1, 2], [3, 4, 5]]
	assert levels.depths.tolist() == [0, 1, 1, 2, 2, 2]


def test_the_parents_may_come_in_any_order_even_with_children_before_parents():
	levels = TreeLevels(np.array([2, 2, -1]))

	assert levels.root == 2
	assert levels.depths.tolist() == [1, 1, 0]


def test_a_single_node_is_a_tree_with_one_level():
	levels = TreeLevels(np.array([-1]))

	assert [level.tolist() for level in levels.levels] == [[0]]


@pytest.mark.parametrize(
	"parents, message",
	[
		([-1, -1, 0], "exactly one root"),
		([1, 2, 1], "exactly one root"),
		([-1, 2, 1], "not connected"),
		([-1, 5, 0], "does not exist"),
		([-1, 1, 0], "its own parent"),
		([], "no nodes"),
	],
)
def test_a_broken_parent_list_is_refused_in_plain_words(parents, message):
	with pytest.raises(ValueError, match=message):
		TreeLevels(np.array(parents, dtype=int))


def test_the_arrays_given_back_are_copies():
	levels = TreeLevels(np.array([-1, 0, 0]))
	levels.depths[:] = 9
	levels.levels[1][:] = 9

	assert levels.depths.tolist() == [0, 1, 1]
	assert levels.levels[1].tolist() == [1, 2]
