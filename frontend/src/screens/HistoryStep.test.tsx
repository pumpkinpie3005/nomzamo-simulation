import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { HistoryStep } from "./HistoryStep";

const listing = (name: string) => ({ run_id: `id-${name}`, name, created_at: "2026-12-17T10:00:00+00:00", software_version: "0.1.0", headline: `${name} headline` });

function client(runs = [listing("one"), listing("two")]) {
	return {
		listRuns: vi.fn().mockResolvedValue(runs),
		renameRun: vi.fn().mockResolvedValue({}),
		deleteRun: vi.fn().mockResolvedValue(undefined),
	};
}

describe("HistoryStep", () => {
	it("lists the runs of the default project and opens one", async () => {
		const fake = client();
		const onOpen = vi.fn();
		render(<HistoryStep defaultProject="Nomzamo" client={fake} onOpen={onOpen} />);
		fireEvent.click(await screen.findByRole("button", { name: "Open two" }));

		expect(fake.listRuns).toHaveBeenCalledWith("Nomzamo");
		expect(screen.getByRole("list", { name: "Saved runs" }).querySelectorAll("li")).toHaveLength(2);
		expect(onOpen).toHaveBeenCalledWith("id-two");
	});

	it("says so when a project has no runs", async () => {
		render(<HistoryStep defaultProject="Nomzamo" client={client([])} onOpen={() => {}} />);

		expect(await screen.findByText("This project has no saved runs yet.")).toBeInTheDocument();
		expect(screen.queryByRole("list", { name: "Saved runs" })).toBeNull();
	});

	it("lists another project's runs when its name is typed", async () => {
		const fake = client();
		render(<HistoryStep defaultProject="Nomzamo" client={fake} onOpen={() => {}} />);
		fireEvent.change(screen.getByLabelText("Project"), { target: { value: "Other village" } });

		await waitFor(() => expect(fake.listRuns).toHaveBeenLastCalledWith("Other village"));
	});

	it("renames a run on the server and loads the list again", async () => {
		const fake = client();
		render(<HistoryStep defaultProject="Nomzamo" client={fake} onOpen={() => {}} />);
		fireEvent.click(await screen.findByRole("button", { name: "Rename one" }));
		fireEvent.change(screen.getByLabelText("New name for one"), { target: { value: "uno" } });
		fireEvent.click(screen.getByRole("button", { name: "Save the new name" }));

		await waitFor(() => expect(fake.renameRun).toHaveBeenCalledWith("id-one", "uno"));
		await waitFor(() => expect(fake.listRuns).toHaveBeenCalledTimes(2));
	});

	it("deletes a run on the server only after the second click and loads the list again", async () => {
		const fake = client();
		render(<HistoryStep defaultProject="Nomzamo" client={fake} onOpen={() => {}} />);
		fireEvent.click(await screen.findByRole("button", { name: "Delete one" }));
		expect(fake.deleteRun).not.toHaveBeenCalled();
		fireEvent.click(screen.getByRole("button", { name: "Yes, delete one" }));

		await waitFor(() => expect(fake.deleteRun).toHaveBeenCalledWith("id-one"));
		await waitFor(() => expect(fake.listRuns).toHaveBeenCalledTimes(2));
	});

	it("shows the server's sentence when a change is refused", async () => {
		const fake = client();
		fake.renameRun.mockRejectedValue(new Error("The name cannot be blank."));
		render(<HistoryStep defaultProject="Nomzamo" client={fake} onOpen={() => {}} />);
		fireEvent.click(await screen.findByRole("button", { name: "Rename one" }));
		fireEvent.click(screen.getByRole("button", { name: "Save the new name" }));

		expect(await screen.findByRole("alert")).toHaveTextContent("The name cannot be blank.");
	});

	it("uses a general sentence for a refusal without a message, and clears it on the next change", async () => {
		const fake = client();
		fake.deleteRun.mockRejectedValueOnce("odd");
		render(<HistoryStep defaultProject="Nomzamo" client={fake} onOpen={() => {}} />);
		fireEvent.click(await screen.findByRole("button", { name: "Delete one" }));
		fireEvent.click(screen.getByRole("button", { name: "Yes, delete one" }));
		expect(await screen.findByRole("alert")).toHaveTextContent("Something went wrong.");
		fireEvent.click(await screen.findByRole("button", { name: "Delete one" }));
		fireEvent.click(screen.getByRole("button", { name: "Yes, delete one" }));

		await waitFor(() => expect(screen.queryByRole("alert")).toBeNull());
	});

	it("says in a sentence when the list cannot be loaded", async () => {
		const fake = client();
		fake.listRuns.mockRejectedValue(new Error("The server could not be reached."));
		render(<HistoryStep defaultProject="Nomzamo" client={fake} onOpen={() => {}} />);

		expect(await screen.findByRole("alert")).toHaveTextContent("The saved runs could not be listed: The server could not be reached.");
	});
});
