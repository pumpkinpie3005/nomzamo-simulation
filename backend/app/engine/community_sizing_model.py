"""The cohort-level linear programme: cheapest panels and batteries when cohorts trade through a pooled network (D13)."""

import linopy
import numpy as np
import pandas as pd
import xarray as xr

from backend.app import defaults


class CommunitySizingModel:
	"""One representative house per cohort. Houses of every cohort send into and take from one pool."""

	def __init__(
		self,
		demand_watt_hours,
		solar_factors,
		house_counts,
		pv_rand_per_watt_per_year,
		battery_rand_per_watt_hour_per_year,
		network,
		converter_rated_watts=defaults.CONVERTER_RATED_WATTS,
		step_hours=defaults.TIME_STEP_HOURS,
		charge_efficiency=defaults.BATTERY_CHARGE_EFFICIENCY,
		discharge_efficiency=defaults.BATTERY_DISCHARGE_EFFICIENCY,
		min_state_of_charge_fraction=defaults.BATTERY_MIN_STATE_OF_CHARGE_FRACTION,
		max_state_of_charge_fraction=defaults.BATTERY_MAX_STATE_OF_CHARGE_FRACTION,
		start_state_of_charge_fraction=defaults.BATTERY_STARTING_STATE_OF_CHARGE_FRACTION,
		max_charge_power_watts=defaults.BATTERY_MAX_CHARGE_POWER_WATTS,
		max_discharge_power_watts=defaults.BATTERY_MAX_DISCHARGE_POWER_WATTS,
	):
		# demand and solar are (hours, cohorts) for one typical house of each cohort; counts say how many houses each stands for
		self._demand = np.asarray(demand_watt_hours, dtype=float)
		self._sun = np.asarray(solar_factors, dtype=float) * step_hours
		self._counts = np.asarray(house_counts, dtype=float)
		if (
			self._demand.ndim != 2
			or self._demand.shape != self._sun.shape
			or self._counts.shape != (self._demand.shape[1],)
		):
			raise ValueError(
				"Give demand and solar as (hours, cohorts) and one house count per cohort."
			)

		self._prices = (pv_rand_per_watt_per_year, battery_rand_per_watt_hour_per_year)
		self._network = network
		self._rated = converter_rated_watts * step_hours
		self._rules = (charge_efficiency, discharge_efficiency)
		self._soc = (
			min_state_of_charge_fraction,
			max_state_of_charge_fraction,
			start_state_of_charge_fraction,
		)
		self._power_limits = (
			max_charge_power_watts * step_hours,
			max_discharge_power_watts * step_hours,
		)
		self._model = linopy.Model()
		self._coords = {
			"hour": pd.RangeIndex(self._demand.shape[0], name="hour"),
			"cohort": pd.RangeIndex(self._demand.shape[1], name="cohort"),
		}

		return

	def solve(self, allowed_unmet_fraction):
		# returns panel watts and battery watt-hours for one house of each cohort
		self._add_variables()
		self._add_battery_rules()
		self._add_balance_and_pool()
		self._add_targets(allowed_unmet_fraction)
		m = self._model
		counts = xr.DataArray(self._counts, coords={"cohort": self._coords["cohort"]})
		m.add_objective(
			(
				counts
				* (self._prices[0] * m["panel_watts"] + self._prices[1] * m["battery_watt_hours"])
			).sum()
		)
		status, _ = m.solve(solver_name="highs", io_api="lp", output_flag=False, progress=False)
		if status != "ok":
			raise ValueError("The community sizing programme could not be solved.")

		return m["panel_watts"].solution.values.copy(), m[
			"battery_watt_hours"
		].solution.values.copy()

	def _hourly(self, name, upper=np.inf):
		# one non-negative number per hour and cohort, for one house
		return self._model.add_variables(lower=0, upper=upper, coords=self._coords, name=name)

	def _add_variables(self):
		# the two sizes of each cohort, and what a house of each cohort does each hour
		m = self._model
		cohort = [self._coords["cohort"]]
		m.add_variables(lower=0, coords=cohort, name="panel_watts")
		m.add_variables(lower=0, coords=cohort, name="battery_watt_hours")
		self._hourly("unmet", upper=xr.DataArray(self._demand, coords=self._coords))
		self._hourly("curtail")
		self._hourly("charge", upper=self._power_limits[0])
		self._hourly("discharge", upper=self._power_limits[1])
		self._hourly("stored")
		self._hourly("sent", upper=self._rated)
		self._hourly("received")

		return

	def _add_battery_rules(self):
		# the same battery rules as the single-house sizing, for every cohort at once
		m = self._model
		low, high, start = self._soc
		size = m["battery_watt_hours"]
		m.add_constraints(m["stored"] >= low * size, name="stored_low")
		m.add_constraints(m["stored"] <= high * size, name="stored_high")
		change = self._rules[0] * m["charge"] - m["discharge"] / self._rules[1]
		m.add_constraints(
			m["stored"].isel(hour=0) - change.isel(hour=0) == start * size, name="first_hour"
		)
		if self._demand.shape[0] > 1:
			step = (m["stored"] - m["stored"].shift(hour=1).fillna(0) - change).isel(
				hour=slice(1, None)
			)
			m.add_constraints(step == 0, name="battery")
		m.add_constraints(m["stored"].isel(hour=-1) >= start * size, name="no_free_energy")

		return

	def _add_balance_and_pool(self):
		# each house balances its energy, and in every hour the village receives at most what it sends less the loss
		m = self._model
		sun = xr.DataArray(self._sun, coords=self._coords)
		demand = xr.DataArray(self._demand, coords=self._coords)
		counts = xr.DataArray(self._counts, coords={"cohort": self._coords["cohort"]})
		supply = sun * m["panel_watts"] + m["discharge"] + m["received"]
		use = (demand - m["unmet"]) + m["charge"] + m["curtail"] + m["sent"]
		m.add_constraints(supply == use, name="balance")
		total_sent = (counts * m["sent"]).sum("cohort")
		total_received = (counts * m["received"]).sum("cohort")
		m.add_constraints(total_received <= self._network.efficiency * total_sent, name="pool")
		m.add_constraints(
			total_sent <= self._network.transfer_limit_watt_hours, name="transfer_limit"
		)

		return

	def _add_targets(self, allowed_unmet_fraction):
		# every cohort, not just the village, must keep its unmet demand inside the target
		m = self._model
		allowed = xr.DataArray(
			allowed_unmet_fraction * self._demand.sum(axis=0),
			coords={"cohort": self._coords["cohort"]},
		)
		m.add_constraints(m["unmet"].sum("hour") <= allowed, name="target")

		return
