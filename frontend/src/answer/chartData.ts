// Turns the view into the plain rows the charts draw, so the charts themselves hold no logic.
import type { AnswerView } from "./answerView";

export interface CostBar {
	name: string;
	randPerYear: number;
}

export interface SizingBar {
	cohort: string;
	alone: number;
	linked: number;
}

export function costBars(view: AnswerView): CostBar[] {
	// the first bar is the standalone baseline; layouts that cannot be built have no cost and no bar
	const layoutBars = view.layouts.flatMap((layout) =>
		layout.totalRandPerYear === null ? [] : [{ name: layout.name, randPerYear: layout.totalRandPerYear }],
	);
	return [{ name: "Each house alone", randPerYear: view.cost.standaloneRandPerYear }, ...layoutBars];
}

export function panelBars(view: AnswerView): SizingBar[] {
	return view.sizing.map((row) => ({ cohort: row.cohort, alone: row.standalonePanelWatts, linked: row.linkedPanelWatts }));
}

export function batteryBars(view: AnswerView): SizingBar[] {
	return view.sizing.map((row) => ({ cohort: row.cohort, alone: row.standaloneBatteryWattHours, linked: row.linkedBatteryWattHours }));
}
