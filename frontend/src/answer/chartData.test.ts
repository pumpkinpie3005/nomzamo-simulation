import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { batteryBars, costBars, panelBars } from "./chartData";
import { readSummary } from "./readSummary";

const view = () => readSummary(structuredClone(saved) as Record<string, unknown>);

describe("chartData", () => {
	it("starts the cost bars with the baseline and adds one bar per buildable layout", () => {
		const data = view();
		data.layouts = [
			{ ...data.layouts[0], name: "star", totalRandPerYear: 611 },
			{ ...data.layouts[0], name: "ring", buildable: false, totalRandPerYear: null },
			{ ...data.layouts[0], name: "chain", totalRandPerYear: 0 },
		];

		expect(costBars(data)).toEqual([
			{ name: "Each house alone", randPerYear: data.cost.standaloneRandPerYear },
			{ name: "star", randPerYear: 611 },
			{ name: "chain", randPerYear: 0 },
		]);
	});

	it("pairs the alone and linked panel sizes of each cohort", () => {
		const data = view();
		data.sizing = [{ ...data.sizing[0], cohort: "x", standalonePanelWatts: 50, linkedPanelWatts: 30 }];

		expect(panelBars(data)).toEqual([{ cohort: "x", alone: 50, linked: 30 }]);
	});

	it("pairs the alone and linked battery sizes of each cohort", () => {
		const data = view();
		data.sizing = [{ ...data.sizing[0], cohort: "x", standaloneBatteryWattHours: 90, linkedBatteryWattHours: 60 }];

		expect(batteryBars(data)).toEqual([{ cohort: "x", alone: 90, linked: 60 }]);
	});
});
