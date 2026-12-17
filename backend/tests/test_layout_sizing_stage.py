"""Checks the sizing stage hands the right things to the comparer, then runs it once for real on a small village."""

import numpy as np
import pytest

from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_check_hours import CableCheckHours
from backend.app.engine.cable_size_selector import CableSizeSelector
from backend.app.engine.community_sizing_optimiser import CommunitySizingOptimiser
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.app.engine.layout_comparer import LayoutComparer
from backend.app.engine.layout_sizing_stage import LayoutSizingStage
from backend.app.engine.pooled_network_estimator import PooledNetworkEstimator
from backend.tests.flow_examples import network_with_lengths
from backend.tests.study_examples import inputs

CONVERTERS = ConverterModel(1.0, 0.0, 1000.0)


class RecordingComparer:
	"""Stands in for the comparer and remembers what it was given."""

	def compare(self, *arguments):
		self.arguments = arguments

		return "ranking"


def test_the_stage_passes_profiles_check_power_and_the_target_to_the_comparer():
	study = inputs(day_count=2)
	profiles = study.cohort_profiles()
	comparer = RecordingComparer()
	layouts = {"star": "a topology"}
	result = LayoutSizingStage(comparer, CableCheckHours(CONVERTERS)).run(study, profiles, layouts)
	given = comparer.arguments

	assert result == "ranking"
	assert given[0] is layouts
	assert given[1] == pytest.approx(profiles.demand_watt_hours)
	assert given[2] == pytest.approx(profiles.solar_factors)
	assert given[3].tolist() == profiles.house_counts.tolist()
	assert given[4] == pytest.approx(CableCheckHours(CONVERTERS).pick(study))
	assert given[5] == study.settings.allowed_unmet_demand_fraction


def test_a_real_comparer_ranks_a_star_of_the_ten_houses():
	# the hub is the root: ten houses on 10 m arms; the result must be a buildable layout with sizes for both cohorts
	study = inputs(day_count=2)
	costs = CostAssumptions()
	catalogue = CableCatalogue.from_defaults()
	limits = ElectricalLimits(0.5, 50.0)
	comparer = LayoutComparer(
		PooledNetworkEstimator(12.0, typical_trade_watt_hours=10.0, max_voltage_swing_fraction=0.5),
		CommunitySizingOptimiser(costs),
		CableSizeSelector(catalogue, 12.0, CONVERTERS, limits),
		CONVERTERS,
		costs,
	)
	star = network_with_lengths([10] * 10 + [-1], [10.0] * 10, 10)
	stage = LayoutSizingStage(comparer, CableCheckHours(CONVERTERS))
	ranking = stage.run(study, study.cohort_profiles(), {"star": star})
	best = ranking.best()

	assert best.name == "star"
	assert best.sizing.linked_panel_watts.shape == (2,)
	assert np.all(best.sizing.linked_panel_watts >= 0)
	assert ranking.standalone_rand_per_year > 0
