import { gridHouses } from "./houses";
import { newCohort, newDraft } from "./newDraft";
import { problemsBeforeRun } from "./runCheck";
import { toRequest } from "./toRequest";
import type { StudyDraft } from "./types";

function readyDraft(): StudyDraft {
	return {
		...newDraft(),
		houseCount: 4,
		houses: gridHouses(4),
		layouts: [{ name: "star", kind: "star", links: null }],
	};
}

describe("problemsBeforeRun", () => {
	it("is empty for a draft that is ready", () => {
		expect(problemsBeforeRun(readyDraft())).toEqual([]);
	});

	it("asks for the houses' places and a layout when there are none", () => {
		expect(problemsBeforeRun(newDraft())).toEqual([
			"Add the places of the houses on the Network step.",
			"Choose at least one layout to compare.",
		]);
	});

	it("says when the number of places differs from the number of households", () => {
		expect(problemsBeforeRun({ ...readyDraft(), houseCount: 5 })).toEqual([
			"The village has 5 households but 4 places were given.",
		]);
	});

	it("names a house whose kind is not one of the kinds of household", () => {
		const draft = readyDraft();
		draft.houses = draft.houses.map((house) => ({ ...house, cohort: "Ghost" }));

		expect(problemsBeforeRun(draft)).toEqual(["House 1 belongs to Ghost, which is not one of the kinds of household."]);
	});

	it("wants a kind for every house before a cluster layout, and cables before a drawn one", () => {
		const draft = readyDraft();
		draft.layouts = [
			{ name: "cluster", kind: "cluster", links: null },
			{ name: "mine", kind: "drawn", links: null },
		];

		expect(problemsBeforeRun(draft)).toEqual(["A cluster layout needs a cohort for every house.", "The drawn layout mine has no cables yet."]);
		draft.houses = draft.houses.map((house) => ({ ...house, cohort: draft.cohorts[0].name }));
		expect(problemsBeforeRun(draft)).toEqual(["The drawn layout mine has no cables yet."]);
	});

	it("says so when there are more places than households too", () => {
		expect(problemsBeforeRun({ ...readyDraft(), houseCount: 3 })).toEqual(["The village has 3 households but 4 places were given."]);
	});

	it("asks for kinds only for a cluster layout, and also when no houses were given yet", () => {
		const drawnOnly = { ...readyDraft(), layouts: [{ name: "m", kind: "drawn" as const, links: [[0, 1]] as [number, number][] }] };
		const clusterNoHouses = { ...newDraft(), layouts: [{ name: "c", kind: "cluster" as const, links: null }] };

		expect(problemsBeforeRun(drawnOnly)).toEqual([]);
		expect(problemsBeforeRun(clusterNoHouses)).toContain("A cluster layout needs a cohort for every house.");
	});

	it("refuses two layouts with the same name or a blank one", () => {
		const draft = readyDraft();
		draft.layouts = [
			{ name: "a", kind: "star", links: null },
			{ name: "a", kind: "chain", links: null },
		];

		expect(problemsBeforeRun(draft)).toEqual(["Every layout needs its own name."]);
		draft.layouts[1].name = " ";
		expect(problemsBeforeRun(draft)).toEqual(["Every layout needs its own name."]);
	});

	it("keeps the earlier problems about shares first", () => {
		const draft = { ...readyDraft(), cohorts: [newCohort(1, "A", 50)] };

		expect(problemsBeforeRun(draft)[0]).toBe("The shares add up to 50%, but they must add up to 100%.");
	});
});

describe("toRequest", () => {
	it("builds the API request with houses, layouts and settings", () => {
		const draft = readyDraft();
		draft.layouts.push({ name: "mine", kind: "drawn", links: [[0, 1]] });
		const request = toRequest(draft, "Nomzamo", "first look");

		expect(request).toMatchObject({ project: "Nomzamo", run_name: "first look" });
		expect(request.settings.house_count).toBe(4);
		expect(request.houses[0]).toEqual({ label: "House 1", latitude: draft.houses[0].latitude, longitude: draft.houses[0].longitude, cohort: null });
		expect(request.layouts).toEqual([
			{ name: "star", kind: "star" },
			{ name: "mine", kind: "drawn", links: [[0, 1]] },
		]);
	});

	it("sends the bus voltage the person chose, and 12 V when nothing was changed", () => {
		const draft = readyDraft();

		expect(toRequest(draft, "Nomzamo", "a").bus_voltage_volts).toBe(12);
		expect(toRequest({ ...draft, busVoltageVolts: 48 }, "Nomzamo", "a").bus_voltage_volts).toBe(48);
	});
});
