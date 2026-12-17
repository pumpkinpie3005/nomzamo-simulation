import { fireEvent, render, screen } from "@testing-library/react";
import { newDraft } from "../draft/newDraft";
import { CommunityStep } from "./CommunityStep";

describe("CommunityStep", () => {
	it("shows the draft values in labelled boxes", () => {
		render(<CommunityStep draft={newDraft()} onChange={() => {}} />);

		expect(screen.getByLabelText("Community name")).toHaveValue("Nomzamo");
		expect(screen.getByLabelText("Number of households")).toHaveValue(400);
		expect(screen.getByLabelText("Days to simulate")).toHaveValue(365);
		expect(screen.getByLabelText("First day")).toHaveValue("2026-01-01");
	});

	it("sends back a changed copy of the draft and leaves the rest alone", () => {
		const onChange = vi.fn();
		const draft = newDraft();
		render(<CommunityStep draft={draft} onChange={onChange} />);
		fireEvent.change(screen.getByLabelText("Number of households"), { target: { value: "250" } });

		expect(onChange).toHaveBeenCalledWith({ ...draft, houseCount: 250 });
	});

	it("treats an emptied box as zero", () => {
		const onChange = vi.fn();
		render(<CommunityStep draft={newDraft()} onChange={onChange} />);
		fireEvent.change(screen.getByLabelText("Random seed"), { target: { value: "" } });

		expect(onChange.mock.calls[0][0].seed).toBe(0);
	});
});
