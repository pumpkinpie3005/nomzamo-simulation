import { fireEvent, render, screen } from "@testing-library/react";
import { LAYOUT_KINDS_TO_COMPARE } from "../defaults";
import { LayoutPicker } from "./LayoutPicker";

describe("LayoutPicker", () => {
	it("has a tick box with a sentence for every kind", () => {
		render(<LayoutPicker layouts={[]} onChange={() => {}} />);

		expect(screen.getAllByRole("checkbox")).toHaveLength(LAYOUT_KINDS_TO_COMPARE.length);
		expect(screen.getByLabelText(/Every house is joined to one centre/)).not.toBeChecked();
	});

	it("shows ticked layouts as ticked and sends the changed list when one is ticked", () => {
		const onChange = vi.fn();
		render(<LayoutPicker layouts={[{ name: "ring", kind: "ring", links: null }]} onChange={onChange} />);
		fireEvent.click(screen.getByLabelText(/Like a chain, with the last house/));
		expect(onChange).toHaveBeenCalledWith([]);
		fireEvent.click(screen.getByLabelText(/Branches grow out/));

		expect(screen.getByLabelText(/Like a chain, with the last house/)).toBeChecked();
		expect(onChange.mock.calls[1][0].map((layout: { kind: string }) => layout.kind)).toEqual(["ring", "tree"]);
	});
});
