import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef } from "react";
import { MAP_ATTRIBUTION, MAP_HEIGHT_PIXELS, MAP_MAX_ZOOM, MAP_START_ZOOM, MAP_TILE_URL } from "../defaults";
import { cableLines, centreOf } from "../draft/mapGeometry";
import type { HouseDraft, LayoutDraft } from "../draft/types";

interface MapProps {
	houses: HouseDraft[];
	layouts: LayoutDraft[];
}

// Shows the houses as dots and the cables of the drawn layouts as lines, on OpenStreetMap tiles.
export function NetworkMap({ houses, layouts }: MapProps) {
	const container = useRef<HTMLDivElement>(null);

	useEffect(() => {
		const centre = centreOf(houses);
		if (container.current === null || centre === undefined) {
			return undefined;
		}
		const map = L.map(container.current).setView(centre, MAP_START_ZOOM);
		L.tileLayer(MAP_TILE_URL, { attribution: MAP_ATTRIBUTION, maxZoom: MAP_MAX_ZOOM }).addTo(map);
		houses.forEach((house) => L.circleMarker([house.latitude, house.longitude], { radius: 5 }).bindTooltip(house.label).addTo(map));
		cableLines(houses, layouts).forEach((line) => L.polyline(line).addTo(map));
		return () => {
			map.remove(); // so the next draw starts clean
		};
	}, [houses, layouts]);

	if (houses.length === 0) {
		return <p>The map appears when the houses have places.</p>;
	}
	return <div ref={container} role="img" aria-label="Map of the houses and drawn cables" style={{ height: MAP_HEIGHT_PIXELS }} />;
}
