import { fireEvent, render, screen } from "@testing-library/react";
import { newCohort, newDraft } from "../draft/newDraft";
import type { StudyDraft } from "../draft/types";
import { HouseholdsStep } from "./HouseholdsStep";

function twoKinds(): StudyDraft {
	return { ...newDraft(), houseCount: 200, cohorts: [newCohort(1, "Poor", 60), newCohort(2, "Rich", 40)] };
}

describe("HouseholdsStep", () => {
	it("shows each kind with its share and the number of houses it means", () => {
		render(<HouseholdsStep draft={twoKinds()} onChange={() => {}} />);

		expect(screen.getByText("60% (about 120 houses)")).toBeInTheDocument();
		expect(screen.getByText("40% (about 80 houses)")).toBeInTheDocument();
		expect(screen.getByText(/Shares add up to 100%/)).toBeInTheDocument();
	});

	it("moving one share slider rescales the other so the total stays 100", () => {
		const onChange = vi.fn();
		render(<HouseholdsStep draft={twoKinds()} onChange={onChange} />);
		fireEvent.change(screen.getAllByLabelText("Share of the village")[0], { target: { value: "80" } });

		expect(onChange.mock.calls[0][0].cohorts.map((c: { sharePercent: number }) => c.sharePercent)).toEqual([80, 20]);
	});

	it("adding a kind splits the village evenly and gives it a new id", () => {
		const onChange = vi.fn();
		render(<HouseholdsStep draft={twoKinds()} onChange={onChange} />);
		fireEvent.click(screen.getByRole("button", { name: "Add a kind of household" }));
		const cohorts = onChange.mock.calls[0][0].cohorts;

		expect(cohorts.map((c: { id: number }) => c.id)).toEqual([1, 2, 3]);
		expect(cohorts.map((c: { sharePercent: number }) => c.sharePercent)).toEqual([33.33, 33.33, 33.34]);
	});

	it("removing a kind gives its share back to the rest, and the last kind cannot be removed", () => {
		const onChange = vi.fn();
		const { rerender } = render(<HouseholdsStep draft={twoKinds()} onChange={onChange} />);
		fireEvent.click(screen.getByRole("button", { name: "Remove Poor" }));

		expect(onChange.mock.calls[0][0].cohorts.map((c: { sharePercent: number }) => c.sharePercent)).toEqual([100]);
		rerender(<HouseholdsStep draft={newDraft()} onChange={onChange} />);
		expect(screen.queryByRole("button", { name: /Remove/ })).toBeNull();
	});

	it("edits a kind's equipment and the two diversity sliders", () => {
		const onChange = vi.fn();
		render(<HouseholdsStep draft={twoKinds()} onChange={onChange} />);
		fireEvent.change(screen.getAllByLabelText("Solar panel")[1], { target: { value: "120" } });
		fireEvent.change(screen.getByLabelText("Daily routine diversity"), { target: { value: "0.9" } });
		fireEvent.change(screen.getByLabelText("Load size diversity"), { target: { value: "0.1" } });

		expect(onChange.mock.calls[0][0].cohorts[1].panelWatts).toBe(120);
		expect(onChange.mock.calls[0][0].cohorts[0].panelWatts).toBe(50);
		expect(onChange.mock.calls[1][0].routineDiversity).toBe(0.9);
		expect(onChange.mock.calls[2][0].loadSizeDiversity).toBe(0.1);
		expect(screen.getAllByText("Some variety")).toHaveLength(2); // the props did not change, so both stay in the middle
	});

	it("describes the slider position in words", () => {
		render(<HouseholdsStep draft={{ ...twoKinds(), routineDiversity: 1, loadSizeDiversity: 0 }} onChange={() => {}} />);

		expect(screen.getByText("Very different")).toBeInTheDocument();
		expect(screen.getByText("Identical")).toBeInTheDocument();
	});

	it("gives a new kind an id that no other kind has, even when ids start at zero", () => {
		const onChange = vi.fn();
		render(<HouseholdsStep draft={{ ...newDraft(), cohorts: [newCohort(0, "Only", 100)] }} onChange={onChange} />);
		fireEvent.click(screen.getByRole("button", { name: "Add a kind of household" }));

		expect(onChange.mock.calls[0][0].cohorts.map((c: { id: number }) => c.id)).toEqual([0, 1]);
	});
});
