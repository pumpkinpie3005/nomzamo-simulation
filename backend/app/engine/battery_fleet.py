"""The batteries of every house, held as arrays so the engine never loops over houses."""

import copy

import numpy as np

from backend.app import defaults


class BatteryFleet:
	"""Owns the charge of each house's battery and the rules for charging and discharging it.

	Energy offered to charge() and delivered by discharge() is measured at the battery
	terminals. Efficiency losses happen between the terminals and the stored energy,
	so stored energy falls by delivered / discharge_efficiency (prototype convention).
	"""

	def __init__(
		self,
		capacity_watt_hours,
		charge_efficiency=defaults.BATTERY_CHARGE_EFFICIENCY,
		discharge_efficiency=defaults.BATTERY_DISCHARGE_EFFICIENCY,
		min_state_of_charge_fraction=defaults.BATTERY_MIN_STATE_OF_CHARGE_FRACTION,
		max_state_of_charge_fraction=defaults.BATTERY_MAX_STATE_OF_CHARGE_FRACTION,
		max_charge_power_watts=defaults.BATTERY_MAX_CHARGE_POWER_WATTS,
		max_discharge_power_watts=defaults.BATTERY_MAX_DISCHARGE_POWER_WATTS,
		starting_state_of_charge_fraction=defaults.BATTERY_STARTING_STATE_OF_CHARGE_FRACTION,
		step_hours=defaults.TIME_STEP_HOURS,
	):
		# every setting is checked first so a bad value never reaches the simulation
		self._check_settings(
			capacity_watt_hours,
			(charge_efficiency, discharge_efficiency),
			(min_state_of_charge_fraction, max_state_of_charge_fraction),
			(max_charge_power_watts, max_discharge_power_watts),
			starting_state_of_charge_fraction,
			step_hours,
		)

		self._capacity_watt_hours = np.array(capacity_watt_hours, dtype=float)
		self._charge_efficiency = charge_efficiency
		self._discharge_efficiency = discharge_efficiency
		self._min_stored_watt_hours = self._capacity_watt_hours * min_state_of_charge_fraction
		self._max_stored_watt_hours = self._capacity_watt_hours * max_state_of_charge_fraction
		self._max_charge_watt_hours = max_charge_power_watts * step_hours
		self._max_discharge_watt_hours = max_discharge_power_watts * step_hours
		self._stored_watt_hours = self._capacity_watt_hours * starting_state_of_charge_fraction
		self.step_hours = step_hours

		return

	@staticmethod
	def _check_settings(capacities, efficiencies, charge_limits, power_limits, start, step_hours):
		# plain messages, because engineers read these on the settings screen
		if np.any(np.asarray(capacities, dtype=float) < 0):
			raise ValueError("Capacity cannot be negative.")

		if any(not 0 < efficiency <= 1 for efficiency in efficiencies):
			raise ValueError("Efficiencies must be above 0 and at most 1.")

		minimum, maximum = charge_limits
		if not 0 <= minimum < maximum <= 1:
			raise ValueError(
				"Charge limits must be between 0 and 1, and the minimum charge must be below the maximum."
			)

		if any(power < 0 for power in power_limits):
			raise ValueError("Power limits cannot be negative.")

		if not minimum <= start <= maximum:
			raise ValueError("Starting charge must lie between the minimum and maximum charge.")

		if step_hours <= 0:
			raise ValueError("Step length must be above 0 hours.")

		return

	@property
	def count(self):
		# number of houses in the fleet

		return self._capacity_watt_hours.size

	@property
	def stored_watt_hours(self):
		# a copy, so callers cannot edit the stored energy by accident

		return self._stored_watt_hours.copy()

	def state_of_charge_fraction(self):
		# stored share of capacity; houses with no battery report 0 instead of dividing by zero
		has_battery = self._capacity_watt_hours > 0
		capacity_for_division = np.where(has_battery, self._capacity_watt_hours, 1.0)

		return np.where(has_battery, self._stored_watt_hours / capacity_for_division, 0.0)

	def charge(self, offered_watt_hours):
		# store as much of the offered energy as power limit and free space allow
		offered = self._checked_energy(offered_watt_hours)
		free_space_watt_hours = self._max_stored_watt_hours - self._stored_watt_hours
		space_limit_watt_hours = free_space_watt_hours / self._charge_efficiency

		accepted_watt_hours = np.minimum(
			offered, np.minimum(self._max_charge_watt_hours, space_limit_watt_hours)
		)
		self._stored_watt_hours += accepted_watt_hours * self._charge_efficiency

		return accepted_watt_hours

	def discharge(self, requested_watt_hours):
		# give as much of the request as power limit and usable charge allow
		requested = self._checked_energy(requested_watt_hours)
		usable_watt_hours = self._stored_watt_hours - self._min_stored_watt_hours
		available_watt_hours = usable_watt_hours * self._discharge_efficiency

		delivered_watt_hours = np.minimum(
			requested, np.minimum(self._max_discharge_watt_hours, available_watt_hours)
		)
		self._stored_watt_hours -= delivered_watt_hours / self._discharge_efficiency

		return delivered_watt_hours

	def deliverable_above(self, reserve_watt_hours, already_discharged_watt_hours):
		# energy at the terminals that could still be given away this hour while the stored energy stays at
		# or above the reserve (and never below the minimum charge), within what the power limit has left
		reserve = self._checked_energy(reserve_watt_hours)
		already = self._checked_energy(already_discharged_watt_hours)
		floor = np.maximum(reserve, self._min_stored_watt_hours)
		above_floor = np.maximum(self._stored_watt_hours - floor, 0.0)
		power_left = np.maximum(self._max_discharge_watt_hours - already, 0.0)

		return np.minimum(above_floor * self._discharge_efficiency, power_left)

	def charge_needed_to_reach(self, target_stored_watt_hours):
		# energy to offer at the terminals to lift the stored energy to the target (or as near as the
		# power limit and the top charge allow)
		target = np.minimum(
			self._checked_energy(target_stored_watt_hours), self._max_stored_watt_hours
		)
		gap = np.maximum(target - self._stored_watt_hours, 0.0)

		return np.minimum(gap / self._charge_efficiency, self._max_charge_watt_hours)

	def operating_limits(self):
		# copies of everything a planner needs to know, so a linear programme can use the same rules as the simulator
		return {
			"min_stored_watt_hours": self._min_stored_watt_hours.copy(),
			"max_stored_watt_hours": self._max_stored_watt_hours.copy(),
			"max_charge_watt_hours": float(self._max_charge_watt_hours),
			"max_discharge_watt_hours": float(self._max_discharge_watt_hours),
			"charge_efficiency": float(self._charge_efficiency),
			"discharge_efficiency": float(self._discharge_efficiency),
			"stored_watt_hours": self._stored_watt_hours.copy(),
		}

	def copy(self):
		# an independent fleet with the same settings and the same stored energy, for the shadow run

		return copy.deepcopy(self)

	def _checked_energy(self, energy_watt_hours):
		# one non-negative number per house, otherwise the arrays would silently misalign
		energy = np.asarray(energy_watt_hours, dtype=float)

		if energy.shape != (self.count,):
			raise ValueError("Give one value per house.")

		if np.any(energy < 0):
			raise ValueError("Energy cannot be negative.")

		return energy
