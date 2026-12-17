"""Joins the engine parts into a pipeline, every number taken from the defaults or the request (T28)."""

from backend.app import defaults
from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_check_hours import CableCheckHours
from backend.app.engine.cable_size_selector import CableSizeSelector
from backend.app.engine.community_sizing_optimiser import CommunitySizingOptimiser
from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.app.engine.layout_comparer import LayoutComparer
from backend.app.engine.layout_factory import LayoutFactory
from backend.app.engine.layout_sizing_stage import LayoutSizingStage
from backend.app.engine.pooled_network_estimator import PooledNetworkEstimator
from backend.app.engine.sized_study_check import SizedStudyCheck
from backend.app.engine.study_pipeline import StudyPipeline
from backend.app.engine.study_summary_builder import StudySummaryBuilder
from backend.app.engine.tree_assembler import TreeAssembler


class StudyPipelineFactory:
	"""The only place that knows how the parts fit together, so the service and the API need not."""

	def build(self, costs, bus_voltage_volts=defaults.BUS_VOLTAGE_VOLTS):
		# one catalogue, one set of converters and one set of limits are shared by every part
		catalogue = CableCatalogue.from_defaults()
		converters = ConverterModel.from_defaults()
		limits = ElectricalLimits.from_defaults()
		bus = bus_voltage_volts  # the request's choice, so the page can compare 12, 24 and 48 V
		comparer = LayoutComparer(
			PooledNetworkEstimator(
				bus,
				defaults.TYPICAL_TRADE_WATT_HOURS,
				limits.max_deviation_fraction,
			),
			CommunitySizingOptimiser(costs),
			CableSizeSelector(catalogue, bus, converters, limits),
			converters,
			costs,
		)

		return StudyPipeline(
			LayoutFactory(TreeAssembler(catalogue, defaults.CABLE_ROUTE_FACTOR)),
			LayoutSizingStage(comparer, CableCheckHours(converters)),
			SizedStudyCheck(converters, bus, limits.max_deviation_fraction),
			StudySummaryBuilder(),
			catalogue,
		)
