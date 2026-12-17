import { GRID_CENTRE_LATITUDE, GRID_CENTRE_LONGITUDE, GRID_SPACING_METRES, METRES_PER_DEGREE_LATITUDE } from "../defaults";
import type { HouseDraft } from "./types";

export interface ParsedHouses {
	houses: HouseDraft[];
	problems: string[];
}

const LABEL_NAMES = ["label", "name", "id"]; // CONVENTION: accepted headers, like the backend importer
const LATITUDE_NAMES = ["latitude", "lat"];
const LONGITUDE_NAMES = ["longitude", "lon", "lng"];
const COHORT_NAMES = ["cohort", "group", "type"];

function columnOf(header: string[], names: string[]): number {
	return header.findIndex((cell) => names.includes(cell));
}

// Reads pasted or uploaded text with a header row: label, latitude, longitude and, if known, cohort.
export function parseHouses(text: string): ParsedHouses {
	const rows = text.split(/\r?\n/).filter((row) => row.trim() !== "").map((row) => row.split(/[,\t;]/).map((cell) => cell.trim()));
	if (rows.length === 0) {
		return { houses: [], problems: ["The list is empty."] };
	}
	const header = rows[0].map((cell) => cell.toLowerCase());
	const [label, lat, lon, cohort] = [LABEL_NAMES, LATITUDE_NAMES, LONGITUDE_NAMES, COHORT_NAMES].map((names) => columnOf(header, names));
	if (label < 0 || lat < 0 || lon < 0) {
		return { houses: [], problems: ["The first row must name the columns: label, latitude and longitude (and cohort if you know it)."] };
	}
	return readRows(rows.slice(1), { label, lat, lon, cohort });
}

function readRows(rows: string[][], at: { label: number; lat: number; lon: number; cohort: number }): ParsedHouses {
	const houses: HouseDraft[] = [];
	const problems: string[] = [];
	rows.forEach((row, position) => {
		const place = `Row ${position + 2}`; // the header is row 1, as a person counts
		const latitude = Number(row[at.lat]);
		const longitude = Number(row[at.lon]);
		if (!row[at.label]) {
			problems.push(`${place} has no label.`);
		} else if (!Number.isFinite(latitude) || Math.abs(latitude) > 90 || row[at.lat] === "") {
			problems.push(`${place}: the latitude must be a number between -90 and 90.`);
		} else if (!Number.isFinite(longitude) || Math.abs(longitude) > 180 || row[at.lon] === "") {
			problems.push(`${place}: the longitude must be a number between -180 and 180.`);
		} else {
			houses.push({ label: row[at.label], latitude, longitude, cohort: at.cohort >= 0 && row[at.cohort] ? row[at.cohort] : null });
		}
	});
	return { houses, problems: [...problems, ...problemsAmong(houses)] };
}

function problemsAmong(houses: HouseDraft[]): string[] {
	const problems: string[] = [];
	const labels = houses.map((house) => house.label);
	const repeated = labels.find((label, index) => labels.indexOf(label) !== index);
	if (repeated !== undefined) {
		problems.push(`The label ${repeated} is used for two houses.`);
	}
	const withCohort = houses.filter((house) => house.cohort !== null).length;
	if (withCohort !== 0 && withCohort !== houses.length) {
		problems.push("Give a cohort for every house or for none of them.");
	}
	return problems;
}

// A sample village on a square grid, so the tool can be tried before real locations exist.
export function gridHouses(count: number): HouseDraft[] {
	const side = Math.ceil(Math.sqrt(count));
	const step = GRID_SPACING_METRES / METRES_PER_DEGREE_LATITUDE;
	const lonStep = step / Math.cos((GRID_CENTRE_LATITUDE * Math.PI) / 180); // a degree of longitude is shorter away from the equator
	return Array.from({ length: count }, (_, index) => ({
		label: `House ${index + 1}`,
		latitude: GRID_CENTRE_LATITUDE + Math.floor(index / side) * step,
		longitude: GRID_CENTRE_LONGITUDE + (index % side) * lonStep,
		cohort: null,
	}));
}
