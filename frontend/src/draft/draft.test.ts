import { problemsWith } from "./checkDraft";
import { newCohort, newDraft } from "./newDraft";
import { toSettings } from "./toSettings";

describe("newDraft", () => {
	it("starts with one cohort holding the whole village and both sliders in the middle", () => {
		const draft = newDraft();

		expect(draft.cohorts).toHaveLength(1);
		expect(draft.cohorts[0].sharePercent).toBe(100);
		expect([draft.routineDiversity, draft.loadSizeDiversity]).toEqual([0.5, 0.5]);
		expect(problemsWith(draft)).toEqual([]);
	});
});

describe("toSettings", () => {
	it("uses the API names and keeps every cohort value", () => {
		const draft = { ...newDraft(), houseCount: 12, dayCount: 3, seed: 7, routineDiversity: 0.2 };
		const settings = toSettings(draft);

		expect(settings).toMatchObject({ house_count: 12, day_count: 3, seed: 7, routine_diversity: 0.2, load_size_diversity: 0.5 });
		expect(settings.cohorts[0]).toEqual({
			name: "Typical house",
			share_percent: 100,
			pv_rated_peak_watts: 50,
			battery_capacity_watt_hours: 90,
			fridge_ownership_percent: 15,
			tv_ownership_percent: 40,
		});
	});
});

describe("problemsWith", () => {
	it("names each problem in a plain sentence", () => {
		const draft = { ...newDraft(), communityName: " ", houseCount: 0, dayCount: 0 };
		draft.cohorts = [newCohort(1, "A", 60), newCohort(2, "A", 30), newCohort(3, "", 0)];

		expect(problemsWith(draft)).toEqual([
			"Give the community a name.",
			"The village needs at least one household.",
			"The run needs at least one day.",
			"Every kind of household needs a name.",
			"Two kinds of household have the same name.",
			"The shares add up to 90%, but they must add up to 100%.",
		]);
	});

	it("refuses part households", () => {
		expect(problemsWith({ ...newDraft(), houseCount: 2.5 })).toContain("The village needs at least one household.");
	});
});
