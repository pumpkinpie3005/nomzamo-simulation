"""Times the study at several village sizes, each in its own process so peak memory is honest (T22).

Run:  uv run python -m backend.benchmarks.run_benchmarks
"""

import json
import resource
import subprocess
import sys
import time

from backend.benchmarks.synthetic_village import SyntheticVillage

SIZES_AND_HOURS = ((400, 8760), (2000, 8760), (10000, 8760))  # houses and hours: a whole year each
KILOBYTES_PER_MEGABYTE = 1024


def measure(house_count, hour_count):
	# builds the village, runs it, and reports the seconds it took and the peak memory of this process
	started = time.perf_counter()
	village = SyntheticVillage(house_count)
	built = time.perf_counter()
	result = village.run(hour_count)
	finished = time.perf_counter()
	peak_megabytes = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / KILOBYTES_PER_MEGABYTE

	return {
		"houses": house_count,
		"hours": hour_count,
		"build_seconds": round(built - started, 2),
		"run_seconds": round(finished - built, 2),
		"seconds_per_hour": round((finished - built) / hour_count, 5),
		"peak_megabytes": round(peak_megabytes),
		"energy_sold_kwh": round(float(result.totals.sent_watt_hours.sum()) / 1000.0, 1),
		"balance_error_wh": round(result.totals.balance_error_watt_hours(), 6),
	}


def main(arguments):
	# with two arguments, time one size in this process; with none, time every size in its own process
	if len(arguments) == 2:
		print(json.dumps(measure(int(arguments[0]), int(arguments[1]))))

		return

	for house_count, hour_count in SIZES_AND_HOURS:
		command = [
			sys.executable,
			"-m",
			"backend.benchmarks.run_benchmarks",
			str(house_count),
			str(hour_count),
		]
		print(
			subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip(),
			flush=True,
		)

	return


if __name__ == "__main__":
	main(sys.argv[1:])
