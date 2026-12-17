import { gridHouses, parseHouses } from "./houses";

describe("parseHouses", () => {
	it("reads a header row and houses, with commas, tabs or semicolons", () => {
		const comma = parseHouses("label,latitude,longitude\nA,-26.5,29.9\nB,-26.6,30.0");
		const tab = parseHouses("Name\tLat\tLng\nA\t-26.5\t29.9");

		expect(comma.problems).toEqual([]);
		expect(comma.houses).toEqual([
			{ label: "A", latitude: -26.5, longitude: 29.9, cohort: null },
			{ label: "B", latitude: -26.6, longitude: 30, cohort: null },
		]);
		expect(tab.houses[0]).toMatchObject({ label: "A", latitude: -26.5, longitude: 29.9 });
		expect(parseHouses("label;latitude;longitude\nA;1;2").houses).toHaveLength(1);
	});

	it("keeps the cohort column when there is one", () => {
		const parsed = parseHouses("label,latitude,longitude,cohort\nA,1,2,Poor\nB,1,2.1,Rich");

		expect(parsed.houses.map((house) => house.cohort)).toEqual(["Poor", "Rich"]);
	});

	it("says in a sentence what is wrong, counting rows as a person does", () => {
		const parsed = parseHouses("label,latitude,longitude\n,1,2\nB,95,2\nC,1,200\nD,,2\nE,x,2");

		expect(parsed.problems).toEqual([
			"Row 2 has no label.",
			"Row 3: the latitude must be a number between -90 and 90.",
			"Row 4: the longitude must be a number between -180 and 180.",
			"Row 5: the latitude must be a number between -90 and 90.",
			"Row 6: the latitude must be a number between -90 and 90.",
		]);
		expect(parsed.houses).toEqual([]);
	});

	it("refuses missing columns, empty lists, repeated labels and half-given cohorts", () => {
		expect(parseHouses("").problems).toEqual(["The list is empty."]);
		expect(parseHouses("a,b,c\n1,2,3").problems[0]).toMatch(/must name the columns/);
		expect(parseHouses("label,latitude,longitude\nA,1,2\nA,1,3").problems).toEqual(["The label A is used for two houses."]);
		expect(parseHouses("label,latitude,longitude,cohort\nA,1,2,x\nB,1,3,").problems).toEqual(["Give a cohort for every house or for none of them."]);
	});
});

describe("parseHouses limits", () => {
	it("accepts the poles and the date line but nothing beyond them", () => {
		expect(parseHouses("label,latitude,longitude\nA,90,180\nB,-90,-180").problems).toEqual([]);
		expect(parseHouses("label,latitude,longitude\nA,90.5,0").problems).toHaveLength(1);
		expect(parseHouses("label,latitude,longitude\nA,0,180.5").problems).toHaveLength(1);
	});
});

describe("gridHouses", () => {
	it("lays houses on a square grid about the set spacing apart", () => {
		const houses = gridHouses(4);

		expect(houses.map((house) => house.label)).toEqual(["House 1", "House 2", "House 3", "House 4"]);
		expect(houses[2].latitude - houses[0].latitude).toBeCloseTo(30 / 111_320, 8);
		expect(houses[1].latitude).toBe(houses[0].latitude);
		expect(houses[1].longitude).toBeGreaterThan(houses[0].longitude);
	});

	it("keeps the east-west spacing at the set distance too, because a degree of longitude is shorter away from the equator", () => {
		const [first, second] = gridHouses(4);
		const metres = (second.longitude - first.longitude) * 111_320 * Math.cos((first.latitude * Math.PI) / 180);

		expect(metres).toBeCloseTo(30, 3);
	});

	it("starts a new row after a full row, so nine houses make three rows of three", () => {
		const rows = gridHouses(9).map((house) => house.latitude);

		expect(rows[2]).toBe(rows[0]);
		expect(rows[3]).toBeGreaterThan(rows[2]);
		expect(rows[6]).toBeGreaterThan(rows[3]);
	});

	it("makes exactly the number asked for, even when it is not a square", () => {
		expect(gridHouses(7)).toHaveLength(7);
		expect(gridHouses(0)).toEqual([]);
	});
});
