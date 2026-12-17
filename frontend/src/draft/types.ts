// What the person is editing before a study starts. Names are the page's; toSettings maps them to the API's.
export interface CohortDraft {
	id: number; // stays the same when the name changes, so React keeps the right row
	name: string;
	sharePercent: number;
	panelWatts: number;
	batteryWattHours: number;
	fridgePercent: number;
	tvPercent: number;
}

export interface StudyDraft {
	communityName: string;
	houseCount: number;
	startDate: string;
	dayCount: number;
	seed: number;
	cohorts: CohortDraft[];
	routineDiversity: number;
	loadSizeDiversity: number;
}
