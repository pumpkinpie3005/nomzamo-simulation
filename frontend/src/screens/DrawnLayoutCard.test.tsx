import { fireEvent, render, screen } from "@testing-library/react";
import { gridHouses } from "../draft/houses";
import type { LayoutDraft } from "../draft/types";
import { DrawnLayoutCard } from "./DrawnLayoutCard";

const houses = gridHouses(4);
const empty: LayoutDraft = { name: "mine", kind: "drawn", links: null };

describe("DrawnLayoutCard", () => {
	it("joins the two chosen houses and sends the layout back with the cable", () => {
		const onChange = vi.fn();
		render(<DrawnLayoutCard layout={empty} houses={houses} onChange={onChange} onRemove={() => {}} />);
		fireEvent.change(screen.getByLabelText("From house"), { target: { value: "2" } });
		fireEvent.change(screen.getByLabelText("To house"), { target: { value: "3" } });
		fireEvent.click(screen.getByRole("button", { name: "Join these two houses" }));

		expect(onChange).toHaveBeenCalledWith({ ...empty, links: [[2, 3]] });
	});

	it("starts with the first two houses chosen", () => {
		render(<DrawnLayoutCard layout={empty} houses={houses} onChange={() => {}} onRemove={() => {}} />);

		expect(screen.getByLabelText("From house")).toHaveValue("0");
		expect(screen.getByLabelText("To house")).toHaveValue("1");
	});

	it("says why a cable is refused", () => {
		render(<DrawnLayoutCard layout={empty} houses={houses} onChange={() => {}} onRemove={() => {}} />);
		fireEvent.change(screen.getByLabelText("To house"), { target: { value: "0" } });
		fireEvent.click(screen.getByRole("button", { name: "Join these two houses" }));

		expect(screen.getByRole("status")).toHaveTextContent("A cable needs two different houses.");
	});

	it("lists cables by house label and removes one", () => {
		const onChange = vi.fn();
		const layout = { ...empty, links: [[0, 1], [1, 2]] as [number, number][] };
		render(<DrawnLayoutCard layout={layout} houses={houses} onChange={onChange} onRemove={() => {}} />);
		fireEvent.click(screen.getByRole("button", { name: "Remove cable House 2 to House 3" }));

		expect(screen.getByRole("button", { name: "Remove cable House 1 to House 2" })).toBeInTheDocument();
		expect(onChange).toHaveBeenCalledWith({ ...empty, links: [[0, 1]] });
	});

	it("renames the layout and can remove it", () => {
		const onChange = vi.fn();
		const onRemove = vi.fn();
		render(<DrawnLayoutCard layout={empty} houses={houses} onChange={onChange} onRemove={onRemove} />);
		fireEvent.change(screen.getByLabelText("Layout name"), { target: { value: "loop" } });
		fireEvent.click(screen.getByRole("button", { name: "Remove layout mine" }));

		expect(onChange).toHaveBeenCalledWith({ ...empty, name: "loop" });
		expect(onRemove).toHaveBeenCalled();
	});
});
