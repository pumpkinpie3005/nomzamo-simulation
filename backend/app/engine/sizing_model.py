"""The linear programme behind sizing: the cheapest panel and battery that keep unmet demand within the target (E1, E2)."""

import linopy
import numpy as np
import pandas as pd
import xarray as xr

from backend.app import defaults


class SizingModel:
	"""One representative house. Panel size and battery size are unknowns, and the hours follow from them."""

	def __init__(
		self,
		demand_watt_hours,
		solar_factors,
		pv_rand_per_watt_per_year,
		battery_rand_per_watt_hour_per_year,
		step_hours=defaults.TIME_STEP_HOURS,
		charge_efficiency=defaults.BATTERY_CHARGE_EFFICIENCY,
		discharge_efficiency=defaults.BATTERY_DISCHARGE_EFFICIENCY,
		min_state_of_charge_fraction=defaults.BATTERY_MIN_STATE_OF_CHARGE_FRACTION,
		max_state_of_charge_fraction=defaults.BATTERY_MAX_STATE_OF_CHARGE_FRACTION,
		start_state_of_charge_fraction=defaults.BATTERY_STARTING_STATE_OF_CHARGE_FRACTION,
		max_charge_power_watts=defaults.BATTERY_MAX_CHARGE_POWER_WATTS,
		max_discharge_power_watts=defaults.BATTERY_MAX_DISCHARGE_POWER_WATTS,
	):
		# the battery rules are the same ones the simulator uses, all with defaults from defaults.py
		self._demand = np.asarray(demand_watt_hours, dtype=float)
		self._sun = np.asarray(solar_factors, dtype=float) * step_hours
		if self._demand.ndim != 1 or self._demand.shape != self._sun.shape:
			raise ValueError("Give one demand and one solar factor for every hour of one house.")

		self._prices = (pv_rand_per_watt_per_year, battery_rand_per_watt_hour_per_year)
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
		self._hours = pd.RangeIndex(self._demand.size, name="hour")

		return

	def solve(self, allowed_unmet_fraction):
		# returns panel watts, battery watt-hours and the unmet demand over the run, in watt-hours
		self._add_variables()
		self._add_battery_rules()
		self._add_balance_and_target(allowed_unmet_fraction)
		m = self._model
		m.add_objective(
			self._prices[0] * m["panel_watts"] + self._prices[1] * m["battery_watt_hours"]
		)
		status, _ = m.solve(solver_name="highs", io_api="lp", output_flag=False, progress=False)
		if status != "ok":
			raise ValueError("The sizing programme could not be solved.")

		return (
			float(m["panel_watts"].solution),
			float(m["battery_watt_hours"].solution),
			float(m["unmet"].solution.sum()),
		)

	def _hourly(self, name, upper=np.inf):
		# one non-negative number per hour
		return self._model.add_variables(lower=0, upper=upper, coords=[self._hours], name=name)

	def _add_variables(self):
		# the two sizes, and what the house does each hour
		m = self._model
		m.add_variables(lower=0, name="panel_watts")
		m.add_variables(lower=0, name="battery_watt_hours")
		self._hourly("unmet", upper=xr.DataArray(self._demand, coords=[self._hours]))
		self._hourly("curtail")
		self._hourly("charge", upper=self._power_limits[0])
		self._hourly("discharge", upper=self._power_limits[1])
		self._hourly("stored")

		return

	def _add_battery_rules(self):
		# stored energy stays between its limits (which grow with the battery), moves by what goes in and out, and
		# ends no lower than it started, so the battery cannot be emptied for free
		m = self._model
		low, high, start = self._soc
		size = m["battery_watt_hours"]
		m.add_constraints(m["stored"] >= low * size, name="stored_low")
		m.add_constraints(m["stored"] <= high * size, name="stored_high")
		change = self._rules[0] * m["charge"] - m["discharge"] / self._rules[1]
		m.add_constraints(
			m["stored"].isel(hour=0) - change.isel(hour=0) == start * size, name="first_hour"
		)
		if self._demand.size > 1:
			step = (m["stored"] - m["stored"].shift(hour=1).fillna(0) - change).isel(
				hour=slice(1, None)
			)
			m.add_constraints(step == 0, name="battery")
		m.add_constraints(m["stored"].isel(hour=-1) >= start * size, name="no_free_energy")

		return

	def _add_balance_and_target(self, allowed_unmet_fraction):
		# sun and battery output meet the load, the battery or the bin; unmet demand stays inside the target
		m = self._model
		sun = xr.DataArray(self._sun, coords=[self._hours])
		demand = xr.DataArray(self._demand, coords=[self._hours])
		supply = sun * m["panel_watts"] + m["discharge"]
		use = (demand - m["unmet"]) + m["charge"] + m["curtail"]
		m.add_constraints(supply == use, name="balance")
		m.add_constraints(
			m["unmet"].sum() <= allowed_unmet_fraction * self._demand.sum(), name="target"
		)

		return
