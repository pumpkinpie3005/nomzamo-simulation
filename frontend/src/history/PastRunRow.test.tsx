import { fireEvent, render, screen } from "@testing-library/react";
import { PastRunRow } from "./PastRunRow";

const run = { run_id: "r1", name: "First look", created_at: "2026-12-17T10:00:00+00:00", software_version: "0.1.0", headline: "Linking does not pay." };

function setup(changes = {}) {
	const handlers = { onOpen: vi.fn(), onRename: vi.fn(), onDelete: vi.fn() };
	render(
		<ul>
			<PastRunRow run={{ ...run, ...changes }} {...handlers} />
		</ul>,
	);
	return handlers;
}

describe("PastRunRow", () => {
	it("shows the name and headline and opens the run", () => {
		const handlers = setup();
		fireEvent.click(screen.getByRole("button", { name: "Open First look" }));

		expect(screen.getByText("First look")).toBeInTheDocument();
		expect(screen.getByText("Linking does not pay.")).toBeInTheDocument();
		expect(handlers.onOpen).toHaveBeenCalledWith("r1");
	});

	it("shows no headline line for a run without one", () => {
		setup({ headline: null });

		expect(screen.queryByText("Linking does not pay.")).toBeNull();
		expect(document.querySelector("li p")).toBeNull();
	});

	it("renames only after the new name is saved, and never to a blank name", () => {
		const handlers = setup();
		fireEvent.click(screen.getByRole("button", { name: "Rename First look" }));
		const box = screen.getByLabelText("New name for First look");
		expect(box).toHaveValue("First look");
		fireEvent.change(box, { target: { value: "  " } });
		expect(screen.getByRole("button", { name: "Save the new name" })).toBeDisabled();
		fireEvent.change(box, { target: { value: "Second try" } });
		fireEvent.click(screen.getByRole("button", { name: "Save the new name" }));

		expect(handlers.onRename).toHaveBeenCalledWith("r1", "Second try");
		expect(screen.queryByLabelText("New name for First look")).toBeNull();
		expect(screen.getByRole("button", { name: "Rename First look" })).toBeInTheDocument();
	});

	it("asks once more before deleting, and can be told to keep the run", () => {
		const handlers = setup();
		fireEvent.click(screen.getByRole("button", { name: "Delete First look" }));

		expect(handlers.onDelete).not.toHaveBeenCalled();
		fireEvent.click(screen.getByRole("button", { name: "Keep it" }));
		expect(screen.getByRole("button", { name: "Delete First look" })).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: "Delete First look" }));
		fireEvent.click(screen.getByRole("button", { name: "Yes, delete First look" }));

		expect(handlers.onDelete).toHaveBeenCalledWith("r1");
	});
});
