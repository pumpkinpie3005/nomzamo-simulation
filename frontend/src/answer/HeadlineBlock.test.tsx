import { render, screen } from "@testing-library/react";
import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { HeadlineBlock } from "./HeadlineBlock";
import { readSummary } from "./readSummary";

const view = () => readSummary(structuredClone(saved) as Record<string, unknown>);

describe("HeadlineBlock", () => {
	it("shows the headline sentence, both yearly costs and every warning", () => {
		render(<HeadlineBlock view={view()} />);

		expect(screen.getByText(/^Linking does not pay/)).toBeInTheDocument();
		expect(screen.getByText(/Upgrading each house on its own costs R390\.1 a year/)).toBeInTheDocument();
		expect(screen.getByText(/The best linked layout \(star\) costs R611\.0 a year/)).toBeInTheDocument();
		expect(screen.getByRole("alert", { name: "Warnings" }).querySelectorAll("li")).toHaveLength(3);
	});

	it("says so when no layout could be built, and shows no warning box without warnings", () => {
		const bare = { ...view(), warnings: [], cost: { ...view().cost, bestLayout: null, bestTotalRandPerYear: null } };
		render(<HeadlineBlock view={bare} />);

		expect(screen.getByText(/No layout could be built\./)).toBeInTheDocument();
		expect(screen.queryByRole("alert")).toBeNull();
	});
});
