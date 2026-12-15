# Code style

Based on the style of your `screen.cpp` sample. That file is C++, so this page translates the habits into Python. Tell me if I read it wrongly.

## Habits taken from your sample
1. **Descriptive names.** `battery_charge_watt_hours`, not `bc`.
2. **A comment on the first line of every function** saying what it does, as in `{   // advance cursor_ one screen element`.
3. **Same-line comments explain why**, not what.
4. **Small functions that do one thing**, about 20 lines. No deep nesting, no nested loops.
5. **An explicit `return` at the end** of functions that return nothing.
6. **Blank lines between steps** inside a function, each step with a short comment.
7. **Tabs for indentation**, as in your file. Ruff is set to tabs in `pyproject.toml` (T01).

## Example (Python)
```python
def charge(self, offered_energy_watt_hours):
	# put energy into every battery, up to its free space
	free_space_watt_hours = self.capacity_watt_hours - self.stored_watt_hours

	# batteries cannot take more than their charge power allows in one hour
	accepted_watt_hours = np.minimum(offered_energy_watt_hours, free_space_watt_hours)
	self.stored_watt_hours += accepted_watt_hours

	return accepted_watt_hours
```

## Rules we add for the engine
- Units are in the name when it helps: `_watts`, `_watt_hours`, `_volts`, `_rand`.
- No engineering number in code. Values come from settings or `defaults.py`.
- Classes own their data and their behaviour. Plain data classes are only for settings in and summaries out.
- Loops run over hours. Work across houses uses arrays, not loops.
- Ruff's rule PLR1711 is turned off in `pyproject.toml` because it deletes the explicit `return` that habit 5 keeps. Check any other auto-fix against these habits before accepting it.
