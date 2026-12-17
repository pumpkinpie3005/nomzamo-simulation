import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { newDraft } from "../draft/newDraft";
import { HousesPanel } from "./HousesPanel";

const LIST = "label,latitude,longitude\nA,-26.5,29.9\nB,-26.6,30.0";

describe("HousesPanel", () => {
	it("reads a pasted list and sets the household count to match", () => {
		const onChange = vi.fn();
		render(<HousesPanel draft={newDraft()} onChange={onChange} />);
		fireEvent.change(screen.getByLabelText("Or paste the list here"), { target: { value: LIST } });
		fireEvent.click(screen.getByRole("button", { name: "Use this list" }));

		expect(onChange.mock.calls[0][0].houses.map((house: { label: string }) => house.label)).toEqual(["A", "B"]);
		expect(onChange.mock.calls[0][0].houseCount).toBe(2);
	});

	it("shows what is wrong and changes nothing when the list has problems", () => {
		const onChange = vi.fn();
		render(<HousesPanel draft={newDraft()} onChange={onChange} />);
		fireEvent.change(screen.getByLabelText("Or paste the list here"), { target: { value: "label,latitude,longitude\nA,95,29" } });
		fireEvent.click(screen.getByRole("button", { name: "Use this list" }));

		expect(screen.getByRole("alert")).toHaveTextContent("Row 2: the latitude must be a number between -90 and 90.");
		expect(onChange).not.toHaveBeenCalled();
	});

	it("reads an uploaded file", async () => {
		const onChange = vi.fn();
		render(<HousesPanel draft={newDraft()} onChange={onChange} />);
		const file = new File([LIST], "houses.csv", { type: "text/csv" });
		fireEvent.change(screen.getByLabelText(/Upload a file/), { target: { files: [file] } });

		await waitFor(() => expect(onChange).toHaveBeenCalled());
		expect(onChange.mock.calls[0][0].houseCount).toBe(2);
		expect(screen.getByLabelText("Or paste the list here")).toHaveValue(LIST);
	});

	it("makes a sample village with as many houses as the draft says", () => {
		const onChange = vi.fn();
		render(<HousesPanel draft={{ ...newDraft(), houseCount: 9 }} onChange={onChange} />);
		fireEvent.click(screen.getByRole("button", { name: "Use a sample village of 9 houses" }));

		expect(onChange.mock.calls[0][0].houses).toHaveLength(9);
	});

	it("says how many houses have a place", () => {
		const { rerender } = render(<HousesPanel draft={newDraft()} onChange={() => {}} />);
		expect(screen.getByText("No places yet.")).toBeInTheDocument();
		rerender(<HousesPanel draft={{ ...newDraft(), houses: [{ label: "A", latitude: 1, longitude: 2, cohort: null }] }} onChange={() => {}} />);

		expect(screen.getByText("1 house has a place.")).toBeInTheDocument();
	});
});
