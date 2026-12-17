import { cableLines, centreOf } from "./mapGeometry";
import type { HouseDraft } from "./types";

const house = (latitude: number, longitude: number): HouseDraft => ({ label: "h", latitude, longitude, cohort: null });

describe("centreOf", () => {
	it("is the middle of the box around the houses, and nothing when there are no houses", () => {
		expect(centreOf([house(-26, 29), house(-28, 31), house(-27, 30)])).toEqual([-27, 30]);
		expect(centreOf([])).toBeUndefined();
	});
});

describe("cableLines", () => {
	it("gives the two end points of each cable of each drawn layout", () => {
		const houses = [house(1, 2), house(3, 4), house(5, 6)];
		const layouts = [
			{ name: "a", kind: "drawn" as const, links: [[0, 1]] as [number, number][] },
			{ name: "b", kind: "drawn" as const, links: [[1, 2]] as [number, number][] },
			{ name: "s", kind: "star" as const, links: null },
		];

		expect(cableLines(houses, layouts)).toEqual([
			[[1, 2], [3, 4]],
			[[3, 4], [5, 6]],
		]);
	});

	it("skips a cable that points at a house that is not there", () => {
		const layouts = [{ name: "a", kind: "drawn" as const, links: [[0, 7], [7, 0], [0, 1]] as [number, number][] }];

		expect(cableLines([house(1, 2), house(3, 4)], layouts)).toHaveLength(1);
	});
});
