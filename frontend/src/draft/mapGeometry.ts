import type { HouseDraft, LayoutDraft } from "./types";

export type Point = [number, number]; // latitude, longitude

// The middle of the houses, for the map to open on; undefined when there are none.
export function centreOf(houses: HouseDraft[]): Point | undefined {
	if (houses.length === 0) {
		return undefined;
	}
	const latitudes = houses.map((house) => house.latitude);
	const longitudes = houses.map((house) => house.longitude);
	return [(Math.min(...latitudes) + Math.max(...latitudes)) / 2, (Math.min(...longitudes) + Math.max(...longitudes)) / 2];
}

// One line (two points) for every cable of every drawn layout; cables to unknown houses are skipped.
export function cableLines(houses: HouseDraft[], layouts: LayoutDraft[]): [Point, Point][] {
	const lines: [Point, Point][] = [];
	for (const layout of layouts) {
		for (const [a, b] of layout.links ?? []) {
			if (houses[a] !== undefined && houses[b] !== undefined) {
				lines.push([[houses[a].latitude, houses[a].longitude], [houses[b].latitude, houses[b].longitude]]);
			}
		}
	}
	return lines;
}
