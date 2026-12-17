// What the Answer page shows, in the page's own words (camelCase, nothing optional that the page cannot do without).
export interface CostView {
	standaloneRandPerYear: number;
	bestLayout: string | null;
	bestTotalRandPerYear: number | null;
	savingRandPerYear: number | null;
	savingShare: number | null;
	linkingPays: boolean;
}

export interface LayoutView {
	name: string;
	buildable: boolean;
	cable: string | null;
	equipmentRandPerYear: number;
	cableRandPerYear: number;
	totalRandPerYear: number | null;
	failureReasons: string[];
}

export interface SizingView {
	cohort: string;
	houseCount: number;
	standalonePanelWatts: number;
	standaloneBatteryWattHours: number;
	linkedPanelWatts: number;
	linkedBatteryWattHours: number;
}

export interface CheckView {
	housesMeetingTarget: number;
	houseCount: number;
	unmetFractionByCohort: Record<string, number>;
	cohortsMeetingTarget: Record<string, boolean>;
	housesWorseOff: number;
	unmetKwh: number;
	standaloneUnmetKwh: number;
	energySoldKwh: number;
	cableLossKwh: number;
}

export interface AnswerView {
	headline: string;
	warnings: string[];
	communityName: string;
	solarSource: string;
	allowedUnmetFraction: number;
	cost: CostView;
	layouts: LayoutView[];
	sizing: SizingView[];
	check: CheckView | null;
}
