import { FRACTION_DECIMALS, PERCENT_PER_FRACTION } from "../defaults";
import type { StudyDraft } from "./types";

function fractionOf(percent: number): number {
	return Math.round((percent / PERCENT_PER_FRACTION) * FRACTION_DECIMALS) / FRACTION_DECIMALS;
}

// Cost settings in the API's names; the discount is typed as a percent and sent as a fraction.
export function toCosts(draft: StudyDraft) {
	return {
		pv_rand_per_watt: draft.costs.pvRandPerWatt,
		pv_lifetime_years: draft.costs.pvLifetimeYears,
		battery_rand_per_watt_hour: draft.costs.batteryRandPerWattHour,
		battery_lifetime_years: draft.costs.batteryLifetimeYears,
		cable_lifetime_years: draft.costs.cableLifetimeYears,
		discount_rate: fractionOf(draft.costs.discountPercent),
	};
}

// The settings object the API expects (StudySettings in the backend), with snake_case names.
export function toSettings(draft: StudyDraft) {
	return {
		community_name: draft.communityName,
		house_count: draft.houseCount,
		start_date: draft.startDate,
		day_count: draft.dayCount,
		seed: draft.seed,
		routine_diversity: draft.routineDiversity,
		load_size_diversity: draft.loadSizeDiversity,
		allowed_unmet_demand_fraction: fractionOf(draft.allowedUnmetPercent),
		no_house_worse_off: draft.noHouseWorseOff,
		tariffs: {
			solar_rand_per_kilowatt_hour: draft.tariffs.solarRandPerKilowattHour,
			non_solar_rand_per_kilowatt_hour: draft.tariffs.nonSolarRandPerKilowattHour,
			network_fee_rand_per_kilowatt_hour: draft.tariffs.networkFeeRandPerKilowattHour,
		},
		cohorts: draft.cohorts.map((cohort) => ({
			name: cohort.name,
			share_percent: cohort.sharePercent,
			pv_rated_peak_watts: cohort.panelWatts,
			battery_capacity_watt_hours: cohort.batteryWattHours,
			fridge_ownership_percent: cohort.fridgePercent,
			tv_ownership_percent: cohort.tvPercent,
		})),
	};
}
