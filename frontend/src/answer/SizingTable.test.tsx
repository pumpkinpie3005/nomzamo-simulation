import { render, screen, within } from "@testing-library/react";
import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { SizingTable } from "./SizingTable";
import { readSummary } from "./readSummary";

const view = () => readSummary(structuredClone(saved) as Record<string, unknown>);

describe("SizingTable", () => {
	it("shows panel and battery alone and linked for every cohort", () => {
		const first = { ...view().sizing[0], linkedPanelWatts: 31, linkedBatteryWattHours: 47, standalonePanelWatts: 53, standaloneBatteryWattHours: 89 };
		render(<SizingTable sizing={[first]} />);
		const row = screen.getByRole("row", { name: new RegExp(`^${first.cohort} `) });

		expect(within(row).getAllByRole("cell").map((cell) => cell.textContent)).toEqual([
			first.cohort,
			String(first.houseCount),
			String(first.standalonePanelWatts),
			String(first.linkedPanelWatts),
			String(first.standaloneBatteryWattHours),
			String(first.linkedBatteryWattHours),
		]);
	});
});
