import { EXTRA_LOW_VOLTAGE_CEILING } from "../defaults";
import type { CostDraft, StudyDraft, TariffDraft } from "./types";

// One editable price or cost: where it lives in the draft, how it is labelled and what values are allowed.
export interface PriceField {
	group: "tariffs" | "costs" | "target" | "network";
	key: string;
	label: string;
	unit: string;
	note: string;
	min: number;
	max?: number;
	mustBeAboveMin: boolean; // a lifetime of 0 years would divide by zero in the cost spread, so it is refused
	step: number;
}

const PLACEHOLDER_NOTE = "Placeholder: replace it with a real quote or a tariff you have agreed."; // CONVENTION: shown under every number that is not yet sourced

export const PRICE_FIELDS: PriceField[] = [
	{ group: "tariffs", key: "solarRandPerKilowattHour", label: "Price of solar energy", unit: "R/kWh", note: "What a buyer pays for energy that comes straight from a panel. " + PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: false, step: 0.1 },
	{ group: "tariffs", key: "nonSolarRandPerKilowattHour", label: "Price of battery energy", unit: "R/kWh", note: "What a buyer pays for energy that came out of a battery. " + PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: false, step: 0.1 },
	{ group: "tariffs", key: "networkFeeRandPerKilowattHour", label: "Network fee", unit: "R/kWh", note: "Charged on energy delivered across the network. " + PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: false, step: 0.1 },
	{ group: "costs", key: "pvRandPerWatt", label: "Solar panel cost", unit: "R per W", note: "Installed cost. " + PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: false, step: 0.5 },
	{ group: "costs", key: "pvLifetimeYears", label: "Solar panel lifetime", unit: "years", note: PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: true, step: 1 },
	{ group: "costs", key: "batteryRandPerWattHour", label: "Battery cost", unit: "R per Wh", note: "Installed cost. " + PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: false, step: 0.5 },
	{ group: "costs", key: "batteryLifetimeYears", label: "Battery lifetime", unit: "years", note: PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: true, step: 1 },
	{ group: "costs", key: "cableLifetimeYears", label: "Cable lifetime", unit: "years", note: PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: true, step: 1 },
	{ group: "costs", key: "discountPercent", label: "Discount rate", unit: "% a year", note: "Used to spread each purchase over its lifetime. " + PLACEHOLDER_NOTE, min: 0, mustBeAboveMin: false, step: 0.5 },
	{ group: "target", key: "allowedUnmetPercent", label: "Allowed unserved demand", unit: "% of demand", note: "The service target every house should meet. " + PLACEHOLDER_NOTE, min: 0, max: 100, mustBeAboveMin: false, step: 0.5 },
	{ group: "network", key: "busVoltageVolts", label: "Bus voltage", unit: "V", note: "The voltage of the shared cable. A higher voltage carries the same power with less current, so thinner cable can work; above 50 V is outside the extra-low limit. " + PLACEHOLDER_NOTE, min: 0, max: EXTRA_LOW_VOLTAGE_CEILING, mustBeAboveMin: true, step: 12 },
];

export function valueOf(draft: StudyDraft, field: PriceField): number {
	if (field.group === "tariffs") {
		return draft.tariffs[field.key as keyof TariffDraft];
	}
	if (field.group === "costs") {
		return draft.costs[field.key as keyof CostDraft];
	}
	if (field.group === "network") {
		return draft.busVoltageVolts;
	}
	return draft.allowedUnmetPercent;
}

export function withValue(draft: StudyDraft, field: PriceField, value: number): StudyDraft {
	if (field.group === "tariffs") {
		return { ...draft, tariffs: { ...draft.tariffs, [field.key]: value } };
	}
	if (field.group === "costs") {
		return { ...draft, costs: { ...draft.costs, [field.key]: value } };
	}
	if (field.group === "network") {
		return { ...draft, busVoltageVolts: value };
	}
	return { ...draft, allowedUnmetPercent: value };
}

// Plain-sentence problems with the prices, one per bad number.
export function priceProblems(draft: StudyDraft): string[] {
	const problems: string[] = [];
	for (const field of PRICE_FIELDS) {
		const value = valueOf(draft, field);
		const label = field.label.toLowerCase();
		if (!Number.isFinite(value) || value < field.min || (field.mustBeAboveMin && value <= field.min)) {
			problems.push(field.mustBeAboveMin ? `The ${label} must be more than ${field.min}.` : `The ${label} cannot be below ${field.min}.`);
		} else if (field.max !== undefined && value > field.max) {
			problems.push(`The ${label} cannot be above ${field.max}.`);
		}
	}
	return problems;
}
