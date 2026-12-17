import type { LayoutDraft, LayoutKind } from "./types";

// Ticks or unticks a plain layout (star, chain, ring, tree, cluster); its name is its kind.
export function toggleKind(layouts: LayoutDraft[], kind: LayoutKind): LayoutDraft[] {
	if (layouts.some((layout) => layout.kind === kind)) {
		return layouts.filter((layout) => layout.kind !== kind);
	}
	return [...layouts, { name: kind, kind, links: null }];
}

export interface LinkResult {
	layout: LayoutDraft;
	problem: string | null;
}

// Adds a cable between two houses (numbers from 0) to a drawn layout, refusing nonsense in plain words.
export function addLink(layout: LayoutDraft, first: number, second: number, houseCount: number): LinkResult {
	const links = layout.links ?? [];
	const outside = [first, second].some((house) => !Number.isInteger(house) || house < 0 || house >= houseCount);
	if (outside) {
		return { layout, problem: "Choose two houses from the list." };
	}
	if (first === second) {
		return { layout, problem: "A cable needs two different houses." };
	}
	if (links.some(([a, b]) => (a === first && b === second) || (a === second && b === first))) {
		return { layout, problem: "Those two houses are already joined." };
	}
	return { layout: { ...layout, links: [...links, [first, second]] }, problem: null };
}

export function removeLink(layout: LayoutDraft, position: number): LayoutDraft {
	const links = (layout.links ?? []).filter((_, index) => index !== position);
	return { ...layout, links: links.length > 0 ? links : null };
}

// Adds an empty drawn layout with a name that no other layout has.
export function addDrawn(layouts: LayoutDraft[]): LayoutDraft[] {
	const taken = new Set(layouts.map((layout) => layout.name));
	let number = 1;
	while (taken.has(`drawn ${number}`)) {
		number += 1;
	}
	return [...layouts, { name: `drawn ${number}`, kind: "drawn", links: null }];
}
