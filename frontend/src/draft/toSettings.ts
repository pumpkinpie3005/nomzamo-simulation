import type { StudyDraft } from "./types";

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
