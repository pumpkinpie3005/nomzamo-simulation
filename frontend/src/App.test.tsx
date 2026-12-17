import { fireEvent, render, screen } from "@testing-library/react";
import { App } from "./App";
import { STEPS } from "./steps";

describe("App", () => {
	it("shows a button for every step and starts on the first", () => {
		render(<App />);

		expect(screen.getAllByRole("button")).toHaveLength(STEPS.length);
		expect(screen.getByRole("button", { name: /Community/ })).toHaveAttribute("aria-current", "step");
		expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Community");
	});

	it("moves to the step that is chosen and shows its hint", () => {
		render(<App />);
		fireEvent.click(screen.getByRole("button", { name: /Prices/ }));

		expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Prices");
		expect(screen.getByText("Check the costs and tariffs.")).toBeInTheDocument();
		expect(screen.getByRole("button", { name: /Community/ })).not.toHaveAttribute("aria-current");
	});
});
