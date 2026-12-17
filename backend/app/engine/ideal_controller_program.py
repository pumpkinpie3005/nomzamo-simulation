"""The best a village could do with perfect foresight: a linear programme that minimises unmet demand (T21)."""

import linopy
import numpy as np
import pandas as pd
import xarray as xr


class IdealControllerProgram:
	"""Houses share energy freely through a network with one overall efficiency. A yardstick, not a controller."""

	def __init__(
		self,
		battery_limits,
		pv_watt_hours,
		demand_watt_hours,
		converter_rated_watt_hours,
		network_efficiency,
	):
		# pv and demand are (hours, houses); the converter rating limits what a house can send or receive in an hour
		self._limits = battery_limits
		self._pv = np.asarray(pv_watt_hours, dtype=float)
		self._demand = np.asarray(demand_watt_hours, dtype=float)
		self._rated = np.broadcast_to(
			np.asarray(converter_rated_watt_hours, dtype=float), self._pv.shape[1:]
		)
		self._network_efficiency = network_efficiency
		self._model = linopy.Model()
		self._coords = {
			"hour": pd.RangeIndex(self._pv.shape[0], name="hour"),
			"house": pd.RangeIndex(self._pv.shape[1], name="house"),
		}

		return

	def solve(self, max_unmet_watt_hours=None):
		# an optional cap on each house's total unmet demand makes the plan leave nobody worse off than that cap
		self._add_variables()
		self._add_battery_rules()
		self._add_balance_and_network()
		if max_unmet_watt_hours is not None:
			self._cap_unmet(np.asarray(max_unmet_watt_hours, dtype=float))
		self._model.add_objective(self._model["unmet"].sum())
		status, _ = self._model.solve(
			solver_name="highs", io_api="lp", output_flag=False, progress=False
		)
		if status != "ok":
			raise ValueError("The ideal controller programme could not be solved.")

		return self._model["unmet"].solution.sum("hour").values

	def _variable(self, name, upper=np.inf):
		# one non-negative number per house and hour
		return self._model.add_variables(lower=0, upper=upper, coords=self._coords, name=name)

	def _add_variables(self):
		# what each house does each hour, all in watt-hours at its terminals
		limits = self._limits
		self._variable("unmet", upper=xr.DataArray(self._demand, coords=self._coords))
		self._variable("curtail")
		self._variable("charge", upper=limits["max_charge_watt_hours"])
		self._variable("discharge", upper=limits["max_discharge_watt_hours"])
		self._variable(
			"sent",
			upper=xr.DataArray(
				np.broadcast_to(self._rated, self._pv.shape).copy(), coords=self._coords
			),
		)
		self._variable("received")
		self._model.add_variables(
			lower=xr.DataArray(
				np.broadcast_to(limits["min_stored_watt_hours"], self._pv.shape).copy(),
				coords=self._coords,
			),
			upper=xr.DataArray(
				np.broadcast_to(limits["max_stored_watt_hours"], self._pv.shape).copy(),
				coords=self._coords,
			),
			coords=self._coords,
			name="stored",
		)

		return

	def _add_battery_rules(self):
		# stored energy moves by what goes in (less its loss) and what comes out (plus its loss), starting from the given charge
		m = self._model
		change = (
			self._limits["charge_efficiency"] * m["charge"]
			- m["discharge"] / self._limits["discharge_efficiency"]
		)
		first = m["stored"].isel(hour=0) - change.isel(hour=0)
		m.add_constraints(
			first
			== xr.DataArray(
				self._limits["stored_watt_hours"], coords={"house": self._coords["house"]}
			),
			name="start",
		)
		if self._pv.shape[0] > 1:
			step = (m["stored"] - m["stored"].shift(hour=1).fillna(0) - change).isel(
				hour=slice(1, None)
			)
			m.add_constraints(step == 0, name="battery")

		return

	def _add_balance_and_network(self):
		# each house's energy balance, and what the village receives cannot exceed what it sends, less the network loss
		m = self._model
		supply = m["discharge"] + m["received"] + xr.DataArray(self._pv, coords=self._coords)
		use = (
			(xr.DataArray(self._demand, coords=self._coords) - m["unmet"])
			+ m["charge"]
			+ m["curtail"]
			+ m["sent"]
		)
		m.add_constraints(supply == use, name="balance")
		m.add_constraints(
			m["received"].sum("house") <= self._network_efficiency * m["sent"].sum("house"),
			name="network",
		)

		return

	def _cap_unmet(self, caps):
		# total unmet demand of each house over the run may not exceed its cap
		self._model.add_constraints(
			self._model["unmet"].sum("hour")
			<= xr.DataArray(caps, coords={"house": self._coords["house"]}),
			name="cap",
		)

		return
