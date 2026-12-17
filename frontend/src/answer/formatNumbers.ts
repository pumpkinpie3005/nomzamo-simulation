// Turns numbers into the short text the Answer page shows.
import { DISPLAY_DECIMALS } from "../defaults";

export function rand(value: number | null): string {
	// money is shown in rand, and a missing cost is said in words
	return value === null ? "not available" : `R${value.toFixed(DISPLAY_DECIMALS)}`;
}

export function amount(value: number): string {
	// a plain number such as watts, with the same decimals as everything else on the page
	return value.toFixed(DISPLAY_DECIMALS);
}

export function kwh(value: number): string {
	return `${value.toFixed(DISPLAY_DECIMALS)} kWh`;
}

export function percent(fraction: number): string {
	// the summary keeps shares as fractions; people read percentages
	return `${(fraction * 100).toFixed(DISPLAY_DECIMALS)}%`;
}
