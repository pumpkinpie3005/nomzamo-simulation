import * as defaults from "../defaults";
import type { CohortDraft, StudyDraft } from "./types";

// A new cohort with the starting values; the id comes from the caller so it is never reused.
export function newCohort(id: number, name: string, sharePercent: number): CohortDraft {
	return {
		id,
		name,
		sharePercent,
		panelWatts: defaults.COHORT_PANEL_WATTS,
		batteryWattHours: defaults.COHORT_BATTERY_WATT_HOURS,
		fridgePercent: defaults.FRIDGE_PERCENT,
		tvPercent: defaults.TV_PERCENT,
	};
}

// The draft the page starts with: one cohort holding the whole village.
export function newDraft(): StudyDraft {
	return {
		communityName: defaults.COMMUNITY_NAME_DEFAULT,
		houseCount: defaults.HOUSE_COUNT_DEFAULT,
		startDate: defaults.START_DATE_DEFAULT,
		dayCount: defaults.DAY_COUNT_DEFAULT,
		seed: defaults.SEED_DEFAULT,
		cohorts: [newCohort(1, defaults.FIRST_COHORT_NAME, defaults.TOTAL_SHARE_PERCENT)],
		routineDiversity: defaults.DIVERSITY_DEFAULT,
		loadSizeDiversity: defaults.DIVERSITY_DEFAULT,
		houses: [],
		layouts: [],
	};
}
