import { render, screen, within } from "@testing-library/react";
import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { LayoutTable } from "./LayoutTable";
import { readSummary } from "./readSummary";

const view = () => readSummary(structuredClone(saved) as Record<string, unknown>);

describe("LayoutTable", () => {
	it("shows the cable and costs of a buildable layout", () => {
		render(<LayoutTable layouts={view().layouts} />);
		const row = screen.getByRole("row", { name: /star/ });

		expect(within(row).getByText("copper 4 mm2")).toBeInTheDocument();
		expect(within(row).getByText("R611.0")).toBeInTheDocument();
	});

	it("shows the reasons instead of a cable when a layout cannot be built", () => {
		const ring = { ...view().layouts[0], name: "ring", buildable: false, cable: null, totalRandPerYear: null, failureReasons: ["Too much voltage drop.", "Too much current."] };
		render(<LayoutTable layouts={[ring]} />);
		const row = screen.getByRole("row", { name: /ring/ });

		expect(within(row).getByText("Too much voltage drop. Too much current.")).toBeInTheDocument();
		expect(within(row).getByText("not available")).toBeInTheDocument();
	});
});
