import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { gridHouses } from "../draft/houses";
import { newDraft } from "../draft/newDraft";
import type { StudyDraft } from "../draft/types";
import { NetworkStep } from "./NetworkStep";

function Host({ start }: { start: StudyDraft }) {
	const [draft, setDraft] = useState(start);

	return <NetworkStep draft={draft} onChange={setDraft} />;
}

const withHouses = (): StudyDraft => ({ ...newDraft(), houseCount: 4, houses: gridHouses(4) });

describe("NetworkStep", () => {
	it("cannot draw a layout before the houses have places", () => {
		render(<Host start={newDraft()} />);

		expect(screen.getByRole("button", { name: "Draw my own layout" })).toBeDisabled();
		expect(screen.queryByText("Drawn layout")).toBeNull();
	});

	it("needs two houses before a cable can be drawn", () => {
		render(<Host start={{ ...newDraft(), houseCount: 1, houses: gridHouses(1) }} />);

		expect(screen.getByRole("button", { name: "Draw my own layout" })).toBeDisabled();
	});

	it("ticks a plain layout and draws a cable by hand", () => {
		render(<Host start={withHouses()} />);
		fireEvent.click(screen.getByLabelText(/Every house is joined to one centre/));
		fireEvent.click(screen.getByRole("button", { name: "Draw my own layout" }));
		fireEvent.click(screen.getByRole("button", { name: "Join these two houses" }));

		expect(screen.getByLabelText(/Every house is joined to one centre/)).toBeChecked();
		expect(screen.getByRole("button", { name: "Remove cable House 1 to House 2" })).toBeInTheDocument();
	});

	it("keeps typing in a drawn layout's name in the same box", () => {
		render(<Host start={withHouses()} />);
		fireEvent.click(screen.getByRole("button", { name: "Draw my own layout" }));
		const box = screen.getByLabelText("Layout name");
		fireEvent.change(box, { target: { value: "loop" } });

		expect(screen.getByLabelText("Layout name")).toBe(box);
		expect(screen.getByLabelText("Layout name")).toHaveValue("loop");
	});

	it("removes only the drawn layout that was chosen, and leaves the ticked ones", () => {
		render(<Host start={withHouses()} />);
		fireEvent.click(screen.getByLabelText(/Houses are joined one after another/));
		fireEvent.click(screen.getByRole("button", { name: "Draw my own layout" }));
		fireEvent.click(screen.getByRole("button", { name: "Draw my own layout" }));
		fireEvent.click(screen.getByRole("button", { name: "Remove layout drawn 1" }));

		expect(screen.getAllByLabelText("Layout name")).toHaveLength(1);
		expect(screen.getByLabelText("Layout name")).toHaveValue("drawn 2");
		expect(screen.getByLabelText(/Houses are joined one after another/)).toBeChecked();
	});
});
