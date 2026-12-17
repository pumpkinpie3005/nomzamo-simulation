import { evenShares, setShare, totalShare } from "./shares";
import type { CohortDraft } from "./types";

function cohort(id: number, sharePercent: number): CohortDraft {
	return { id, name: `c${id}`, sharePercent, panelWatts: 50, batteryWattHours: 90, fridgePercent: 0, tvPercent: 0 };
}

describe("setShare", () => {
	it("scales the other cohorts in proportion so the total stays 100", () => {
		const result = setShare([cohort(1, 50), cohort(2, 30), cohort(3, 20)], 1, 70);

		expect(result.map((c) => c.sharePercent)).toEqual([70, 18, 12]);
	});

	it("gives the others equal parts when they were all at zero", () => {
		const result = setShare([cohort(1, 100), cohort(2, 0), cohort(3, 0)], 1, 40);

		expect(result.map((c) => c.sharePercent)).toEqual([40, 30, 30]);
	});

	it("keeps the total exactly 100 even when rounding would leave a gap", () => {
		const result = setShare([cohort(1, 34), cohort(2, 33), cohort(3, 33)], 1, 33.33);

		expect(totalShare(result)).toBe(100);
		expect(result[0].sharePercent).toBe(33.33);
		expect(result[1].sharePercent).not.toBe(result[2].sharePercent); // only the last cohort absorbs the rounding
		expect(result[1].sharePercent).toBeGreaterThanOrEqual(result[2].sharePercent);
	});

	it("keeps a lone cohort at 100 and clamps wild values", () => {
		expect(setShare([cohort(1, 100)], 1, 20)[0].sharePercent).toBe(100);
		expect(setShare([cohort(1, 50), cohort(2, 50)], 1, 150).map((c) => c.sharePercent)).toEqual([100, 0]);
		expect(setShare([cohort(1, 50), cohort(2, 50)], 1, -5).map((c) => c.sharePercent)).toEqual([0, 100]);
	});

	it("does not change the cohorts it was given", () => {
		const original = [cohort(1, 50), cohort(2, 50)];
		setShare(original, 1, 10);

		expect(original.map((c) => c.sharePercent)).toEqual([50, 50]);
	});
});

describe("evenShares", () => {
	it("splits the village equally and still adds up to 100", () => {
		expect(evenShares([cohort(1, 0), cohort(2, 0), cohort(3, 0)]).map((c) => c.sharePercent)).toEqual([33.33, 33.33, 33.34]);
		expect(totalShare(evenShares([cohort(1, 0), cohort(2, 0)]))).toBe(100);
	});
});
