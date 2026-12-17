import { render, screen } from "@testing-library/react";
import { BAR_COLOURS, LEGEND_TEXT_COLOUR } from "../defaults";
import { BarsChart } from "./BarsChart";

const rows = [{ label: "Typical house", alone: 50, linked: 30 }];

describe("BarsChart", () => {
	it("shows its title, a bar label and a legend entry per series", () => {
		render(<BarsChart title="Panel size" rows={rows} labelKey="label" valueKeys={[{ key: "alone", name: "Alone" }, { key: "linked", name: "Linked" }]} />);

		expect(screen.getByRole("figure", { name: "Panel size" })).toBeInTheDocument();
		expect(screen.getByText("Typical house")).toBeInTheDocument();
		expect(screen.getByText("Alone")).toBeInTheDocument();
		expect(screen.getByText("Linked")).toBeInTheDocument();
	});

	it("colours each series differently, as the legend shows", () => {
		const { container } = render(<BarsChart title="Panel size" rows={rows} labelKey="label" valueKeys={[{ key: "alone", name: "Alone" }, { key: "linked", name: "Linked" }]} />);
		const fills = Array.from(container.querySelectorAll(".recharts-legend-icon")).map((shape) => shape.getAttribute("fill"));

		expect(fills).toEqual(BAR_COLOURS.slice(0, 2));
	});

	it("writes the legend words in dark text, not in the pale bar colour", () => {
		render(<BarsChart title="Panel size" rows={rows} labelKey="label" valueKeys={[{ key: "alone", name: "Alone" }, { key: "linked", name: "Linked" }]} />);

		expect(screen.getByText("Alone")).toHaveStyle({ color: LEGEND_TEXT_COLOUR });
	});

	it("shows no legend for a single series", () => {
		render(<BarsChart title="Cost" rows={rows} labelKey="label" valueKeys={[{ key: "alone", name: "Alone" }]} />);

		expect(screen.queryByText("Alone")).toBeNull();
	});
});
