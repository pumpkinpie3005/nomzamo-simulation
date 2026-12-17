"""A real pipeline and a four-house village for the pipeline tests. See test_study_pipeline for what they show."""

from backend.app import defaults
from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_check_hours import CableCheckHours
from backend.app.engine.cable_size_selector import CableSizeSelector
from backend.app.engine.community_sizing_optimiser import CommunitySizingOptimiser
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.app.engine.layout_comparer import LayoutComparer
from backend.app.engine.layout_factory import LayoutFactory
from backend.app.engine.layout_request import LayoutRequest
from backend.app.engine.layout_sizing_stage import LayoutSizingStage
from backend.app.engine.pooled_network_estimator import PooledNetworkEstimator
from backend.app.engine.sized_study_check import SizedStudyCheck
from backend.app.engine.study_pipeline import StudyPipeline
from backend.app.engine.study_summary_builder import StudySummaryBuilder
from backend.tests.layout_examples import assembler, locations_from_metres
from backend.tests.study_examples import inputs
from backend.tests.test_sized_study_check import FourWattHours

SQUARE = [[-20.0, -20.0], [20.0, -20.0], [20.0, 20.0], [-20.0, 20.0]]
BUS = 12.0


def pipeline(sample_size=defaults.HOURLY_SAMPLE_HOUSES, check=None):
	catalogue = CableCatalogue.from_defaults()
	converters = ConverterModel.from_defaults()
	limits = ElectricalLimits.from_defaults()
	costs = CostAssumptions()
	comparer = LayoutComparer(
		PooledNetworkEstimator(
			BUS,
			typical_trade_watt_hours=defaults.TYPICAL_TRADE_WATT_HOURS,
			max_voltage_swing_fraction=limits.max_deviation_fraction,
		),
		CommunitySizingOptimiser(costs),
		CableSizeSelector(catalogue, BUS, converters, limits),
		converters,
		costs,
	)

	return StudyPipeline(
		LayoutFactory(assembler()),
		LayoutSizingStage(comparer, CableCheckHours(converters)),
		check or SizedStudyCheck(converters, BUS, limits.max_deviation_fraction),
		StudySummaryBuilder(),
		catalogue,
		sample_size,
	)


def study(square=SQUARE):
	return inputs(
		day_count=2,
		shares=(50.0, 50.0),
		house_count=4,
		demand_source=FourWattHours(),
		locations=locations_from_metres(square),
	)


REQUESTS = [
	LayoutRequest(name="star", kind="star", cable_name="c"),
	LayoutRequest(name="chain", kind="chain", cable_name="c"),
]
