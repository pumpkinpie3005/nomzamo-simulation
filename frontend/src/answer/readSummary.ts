// Reads the saved summary of a run (backend StudySummary.to_dict) into a shape the page can rely on.
import type { AnswerView, CheckView } from "./answerView";

type Plain = Record<string, unknown>;

export class UnreadableSummaryError extends Error {
	constructor(what: string) {
		super(`This run was saved in a format the page cannot read (${what}).`);
		this.name = "UnreadableSummaryError";
	}
}

function plain(value: unknown, what: string): Plain {
	if (typeof value !== "object" || value === null || Array.isArray(value)) {
		throw new UnreadableSummaryError(what);
	}
	return value as Plain;
}

function num(source: Plain, key: string): number {
	const value = source[key];
	if (typeof value !== "number" || !Number.isFinite(value)) {
		throw new UnreadableSummaryError(key);
	}
	return value;
}

function numOrNull(source: Plain, key: string): number | null {
	return source[key] === null || source[key] === undefined ? null : num(source, key);
}

function text(source: Plain, key: string): string {
	if (typeof source[key] !== "string") {
		throw new UnreadableSummaryError(key);
	}
	return source[key] as string;
}

function textOrNull(source: Plain, key: string): string | null {
	return source[key] === null || source[key] === undefined ? null : text(source, key);
}

function list(source: Plain, key: string): Plain[] {
	const value = source[key];
	if (!Array.isArray(value)) {
		throw new UnreadableSummaryError(key);
	}
	return value.map((item) => plain(item, key));
}

function readCheck(raw: unknown): CheckView | null {
	if (raw === null || raw === undefined) {
		return null;
	}
	const check = plain(raw, "check");
	const unmet = plain(check.unmet_fraction_by_cohort, "unmet_fraction_by_cohort");
	const meeting = plain(check.cohorts_meeting_target, "cohorts_meeting_target");
	return {
		housesMeetingTarget: num(check, "houses_meeting_target"),
		houseCount: num(check, "house_count"),
		unmetFractionByCohort: Object.fromEntries(Object.keys(unmet).map((name) => [name, num(unmet, name)])),
		cohortsMeetingTarget: Object.fromEntries(Object.keys(meeting).map((name) => [name, meeting[name] === true])),
		housesWorseOff: num(check, "houses_worse_off"),
		unmetKwh: num(check, "unmet_kwh"),
		standaloneUnmetKwh: num(check, "standalone_unmet_kwh"),
		energySoldKwh: num(check, "energy_sold_kwh"),
		cableLossKwh: num(check, "cable_loss_kwh"),
	};
}

export function readSummary(raw: Record<string, unknown>): AnswerView {
	const community = plain(raw.community, "community");
	const cost = plain(raw.cost, "cost");
	if (!Array.isArray(raw.warnings) || raw.warnings.some((warning) => typeof warning !== "string")) {
		throw new UnreadableSummaryError("warnings");
	}
	return {
		headline: text(raw, "headline"),
		warnings: raw.warnings as string[],
		communityName: text(community, "name"),
		solarSource: text(community, "solar_source"),
		allowedUnmetFraction: num(community, "allowed_unmet_fraction"),
		cost: {
			standaloneRandPerYear: num(cost, "standalone_rand_per_year"),
			bestLayout: textOrNull(cost, "best_layout"),
			bestTotalRandPerYear: numOrNull(cost, "best_total_rand_per_year"),
			savingRandPerYear: numOrNull(cost, "saving_rand_per_year"),
			savingShare: numOrNull(cost, "saving_share"),
			linkingPays: cost.linking_pays === true,
		},
		layouts: list(raw, "layouts").map((layout) => ({
			name: text(layout, "name"),
			buildable: layout.buildable === true,
			cable: textOrNull(layout, "cable"),
			equipmentRandPerYear: num(layout, "equipment_rand_per_year"),
			cableRandPerYear: num(layout, "cable_rand_per_year"),
			totalRandPerYear: numOrNull(layout, "total_rand_per_year"),
			failureReasons: Array.isArray(layout.failure_reasons) ? (layout.failure_reasons as string[]) : [],
		})),
		sizing: list(raw, "sizing").map((row) => ({
			cohort: text(row, "cohort"),
			houseCount: num(row, "house_count"),
			standalonePanelWatts: num(row, "standalone_panel_watts"),
			standaloneBatteryWattHours: num(row, "standalone_battery_watt_hours"),
			linkedPanelWatts: num(row, "linked_panel_watts"),
			linkedBatteryWattHours: num(row, "linked_battery_watt_hours"),
		})),
		check: readCheck(raw.check),
	};
}
