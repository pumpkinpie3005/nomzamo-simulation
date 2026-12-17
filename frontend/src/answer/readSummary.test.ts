import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { readSummary } from "./readSummary";

const raw = () => structuredClone(saved) as Record<string, unknown>;

describe("readSummary", () => {
	it("reads a real saved summary into the shape the page uses", () => {
		const view = readSummary(raw());

		expect(view.headline).toMatch(/^Linking does not pay/);
		expect(view.warnings).toHaveLength(3);
		expect(view.cost.linkingPays).toBe(false);
		expect(view.cost.bestLayout).toBe("star");
		expect(view.cost.standaloneRandPerYear).toBeGreaterThan(0);
		expect(view.layouts[0]).toMatchObject({ name: "star", buildable: true, cable: "copper 4 mm2", failureReasons: [] });
		expect(view.sizing.map((row) => row.cohort)).toEqual(["a", "b"]);
		expect(view.check?.houseCount).toBe(4);
		expect(Object.keys(view.check?.unmetFractionByCohort ?? {})).toEqual(["a", "b"]);
		expect(view.check?.cohortsMeetingTarget).toEqual({ a: false, b: false });
		expect(view.allowedUnmetFraction).toBe(0.05);
	});

	it("accepts a run with no buildable layout: no best layout and no hour-by-hour check", () => {
		const data = raw();
		data.check = null;
		data.sizing = [];
		(data.cost as Record<string, unknown>).best_layout = null;
		(data.cost as Record<string, unknown>).best_total_rand_per_year = null;
		(data.cost as Record<string, unknown>).saving_rand_per_year = null;
		(data.cost as Record<string, unknown>).saving_share = null;
		const view = readSummary(data);

		expect(view.check).toBeNull();
		expect(view.cost.bestLayout).toBeNull();
		expect(view.cost.savingShare).toBeNull();
	});
});
