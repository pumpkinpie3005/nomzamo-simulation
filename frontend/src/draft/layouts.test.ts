import { addDrawn, addLink, removeLink, toggleKind } from "./layouts";
import type { LayoutDraft } from "./types";

const drawn: LayoutDraft = { name: "mine", kind: "drawn", links: null };

describe("toggleKind", () => {
	it("adds a layout named after its kind and removes it again", () => {
		const on = toggleKind([], "star");

		expect(on).toEqual([{ name: "star", kind: "star", links: null }]);
		expect(toggleKind(on, "star")).toEqual([]);
	});

	it("leaves other layouts alone, drawn ones included", () => {
		const result = toggleKind([drawn, { name: "star", kind: "star", links: null }], "star");

		expect(result).toEqual([drawn]);
	});
});

describe("addLink", () => {
	it("joins two houses and keeps the order given", () => {
		const first = addLink(drawn, 2, 0, 4);

		expect(first.problem).toBeNull();
		expect(first.layout.links).toEqual([[2, 0]]);
		expect(addLink(first.layout, 1, 3, 4).layout.links).toEqual([[2, 0], [1, 3]]);
	});

	it("refuses houses outside the village, the same house twice and a repeated cable in either direction", () => {
		const one = addLink(drawn, 0, 1, 4).layout;

		expect(addLink(drawn, 0, 4, 4).problem).toBe("Choose two houses from the list.");
		expect(addLink(drawn, -1, 1, 4).problem).toBe("Choose two houses from the list.");
		expect(addLink(drawn, 1.5, 2, 4).problem).toBe("Choose two houses from the list.");
		expect(addLink(drawn, 2, 2, 4).problem).toBe("A cable needs two different houses.");
		expect(addLink(one, 0, 1, 4).problem).toBe("Those two houses are already joined.");
		expect(addLink(one, 1, 0, 4).problem).toBe("Those two houses are already joined.");
		expect(addLink(one, 0, 1, 4).layout).toBe(one);
	});

	it("accepts the last house", () => {
		expect(addLink(drawn, 0, 3, 4).problem).toBeNull();
	});
});

describe("removeLink and addDrawn", () => {
	it("removes the cable at a position, and goes back to no links when the last one goes", () => {
		const two = { ...drawn, links: [[0, 1], [1, 2]] as [number, number][] };

		expect(removeLink(two, 0).links).toEqual([[1, 2]]);
		expect(removeLink(removeLink(two, 0), 0).links).toBeNull();
	});

	it("gives each new drawn layout a name nobody has", () => {
		const first = addDrawn([]);
		const second = addDrawn(first);
		const gap = addDrawn([{ ...drawn, name: "drawn 2" }]);

		expect(second.map((layout) => layout.name)).toEqual(["drawn 1", "drawn 2"]);
		expect(gap.map((layout) => layout.name)).toEqual(["drawn 2", "drawn 1"]);
	});
});
