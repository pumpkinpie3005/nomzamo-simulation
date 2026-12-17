import { render, screen } from "@testing-library/react";
import { batteryBars, costBars, panelBars } from "./chartData";
import * as bars from "./BarsChart";
import saved from "../../../backend/tests/fixtures/frontend_summary.json";
import { ChartsBlock } from "./ChartsBlock";
import { readSummary } from "./readSummary";

const view = () => readSummary(structuredClone(saved) as Record<string, unknown>);

describe("ChartsBlock", () => {
	it("draws the cost chart and one chart each for panels and batteries", () => {
		render(<ChartsBlock view={view()} />);

		expect(screen.getByRole("figure", { name: "Cost per year (rand)" })).toBeInTheDocument();
		expect(screen.getByRole("figure", { name: "Panel size per house (W)" })).toBeInTheDocument();
		expect(screen.getByRole("figure", { name: "Battery size per house (Wh)" })).toBeInTheDocument();
	});

	it("gives each chart its own rows", () => {
		const spy = vi.spyOn(bars, "BarsChart").mockReturnValue(<div />);
		const data = view();
		render(<ChartsBlock view={data} />);
		const rowsOf = (title: string) => spy.mock.calls.find(([props]) => props.title === title)?.[0].rows;

		expect(rowsOf("Cost per year (rand)")).toEqual(costBars(data));
		expect(rowsOf("Panel size per house (W)")).toEqual(panelBars(data));
		expect(rowsOf("Battery size per house (Wh)")).toEqual(batteryBars(data));
		spy.mockRestore();
	});

	it("draws only the cost chart when no layout could be sized", () => {
		render(<ChartsBlock view={{ ...view(), sizing: [] }} />);

		expect(screen.getAllByRole("figure")).toHaveLength(1);
	});
});
