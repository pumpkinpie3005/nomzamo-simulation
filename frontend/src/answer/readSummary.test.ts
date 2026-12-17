import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { readSummary, UnreadableSummaryError } from "./readSummary";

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

	it("keeps a layout that cannot be built with its reasons and no cost", () => {
		const data = raw();
		data.layouts = [
			{
				name: "ring",
				buildable: false,
				cable: null,
				equipment_rand_per_year: 390,
				cable_rand_per_year: 0,
				total_rand_per_year: null,
				failure_reasons: ["The voltage drop is too large."],
			},
		];
		const view = readSummary(data);

		expect(view.layouts[0]).toMatchObject({ buildable: false, cable: null, totalRandPerYear: null });
		expect(view.layouts[0].failureReasons).toEqual(["The voltage drop is too large."]);
	});

	it("says plainly what is wrong when the summary is not the saved format", () => {
		const missing = raw();
		delete (missing.cost as Record<string, unknown>).standalone_rand_per_year;
		const badWarnings = { ...raw(), warnings: [1] };

		expect(() => readSummary(missing)).toThrow("This run was saved in a format the page cannot read (standalone_rand_per_year).");
		expect(() => readSummary(badWarnings)).toThrow(UnreadableSummaryError);
		expect(() => readSummary({})).toThrow(/community/);
		expect(() => readSummary({ ...raw(), layouts: "x" })).toThrow(/layouts/);
		expect(() => readSummary({ ...raw(), headline: 3 })).toThrow(/headline/);
	});

	it("refuses numbers that are not finite", () => {
		const data = raw();
		(data.cost as Record<string, unknown>).standalone_rand_per_year = Number.NaN;

		expect(() => readSummary(data)).toThrow(/standalone_rand_per_year/);
	});
});
