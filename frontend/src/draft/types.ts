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

export interface HouseDraft {
	label: string;
	latitude: number;
	longitude: number;
	cohort: string | null;
}

export type LayoutKind = "star" | "chain" | "ring" | "tree" | "cluster" | "drawn";

export interface LayoutDraft {
	name: string;
	kind: LayoutKind;
	links: [number, number][] | null; // a drawn layout: pairs of house numbers from 0
}

export interface CostDraft {
	pvRandPerWatt: number;
	pvLifetimeYears: number;
	batteryRandPerWattHour: number;
	batteryLifetimeYears: number;
	cableLifetimeYears: number;
	discountPercent: number;
}

export interface TariffDraft {
	solarRandPerKilowattHour: number;
	nonSolarRandPerKilowattHour: number;
	networkFeeRandPerKilowattHour: number;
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
	houses: HouseDraft[];
	layouts: LayoutDraft[];
	costs: CostDraft;
	tariffs: TariffDraft;
	allowedUnmetPercent: number;
	busVoltageVolts: number;
	noHouseWorseOff: boolean;
}
