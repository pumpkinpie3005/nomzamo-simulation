import { fireEvent, render, screen } from "@testing-library/react";
import { ProjectField } from "./ProjectField";

const projects = [
	{ project: "Nomzamo", run_count: 2 },
	{ project: "Alpha", run_count: 1 },
];

describe("ProjectField", () => {
	it("says how many runs an existing project has", () => {
		render(<ProjectField value="Nomzamo" projects={projects} onChange={() => {}} />);

		expect(screen.getByText("This project has 2 saved runs.")).toBeInTheDocument();
	});

	it("says one saved run in the singular", () => {
		render(<ProjectField value="Alpha" projects={projects} onChange={() => {}} />);

		expect(screen.getByText("This project has 1 saved run.")).toBeInTheDocument();
	});

	it("says a new project will be made for a new name", () => {
		render(<ProjectField value="Brand new" projects={projects} onChange={() => {}} />);

		expect(screen.getByText("A new project is made when the study is saved.")).toBeInTheDocument();
	});

	it("offers every existing project and reports what is typed", () => {
		const onChange = vi.fn();
		const { container } = render(<ProjectField value="" projects={projects} onChange={onChange} />);
		fireEvent.change(screen.getByLabelText("Project (one per community)"), { target: { value: "Alpha" } });

		expect(Array.from(container.querySelectorAll("option")).map((option) => option.value)).toEqual(["Nomzamo", "Alpha"]);
		expect(onChange).toHaveBeenCalledWith("Alpha");
		expect(screen.getByLabelText("Project (one per community)")).toHaveAttribute("list", container.querySelector("datalist")?.id);
	});
});
