import { render, screen } from "@testing-library/react";
import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { CheckList } from "./CheckList";
import { readSummary } from "./readSummary";

const view = () => readSummary(structuredClone(saved) as Record<string, unknown>);

describe("CheckList", () => {
	it("tells the check in short sentences, one per cohort", () => {
		render(<CheckList check={view().check} />);

		expect(screen.getByText("2 of 4 houses meet the allowed share of unmet demand.")).toBeInTheDocument();
		expect(screen.getByText("0 houses are worse off than on their own.")).toBeInTheDocument();
		expect(screen.getByText("a: 5.6% unmet, misses the target.")).toBeInTheDocument();
		expect(screen.getByText(/0\.0 kWh was sold between houses and 0\.0 kWh was lost/)).toBeInTheDocument();
	});

	it("keeps energy sold and cable loss apart", () => {
		const check = { ...view().check!, energySoldKwh: 12.3, cableLossKwh: 0.4, unmetKwh: 1.5, standaloneUnmetKwh: 7.5 };
		render(<CheckList check={check} />);

		expect(screen.getByText("12.3 kWh was sold between houses and 0.4 kWh was lost in the cables.")).toBeInTheDocument();
		expect(screen.getByText("Unmet demand is 1.5 kWh when linked and 7.5 kWh on their own.")).toBeInTheDocument();
	});

	it("says there was no check when no layout could be built", () => {
		render(<CheckList check={null} />);

		expect(screen.getByText(/no hour-by-hour check/)).toBeInTheDocument();
	});

	it("says meets when a cohort meets the target", () => {
		const check = { ...view().check!, cohortsMeetingTarget: { a: true, b: false } };
		render(<CheckList check={check} />);

		expect(screen.getByText("a: 5.6% unmet, meets the target.")).toBeInTheDocument();
	});
});
