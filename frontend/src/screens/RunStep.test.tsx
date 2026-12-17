import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { gridHouses } from "../draft/houses";
import { newDraft } from "../draft/newDraft";
import type { StudyDraft } from "../draft/types";
import { RunStep } from "./RunStep";

function readyDraft(): StudyDraft {
	return { ...newDraft(), houseCount: 4, dayCount: 2, houses: gridHouses(4), layouts: [{ name: "star", kind: "star", links: null }] };
}

function client(job: object = { job_id: "j", status: "done", message: "", run_id: "r9", error: null }) {
	return {
		startStudy: vi.fn().mockResolvedValue({ job_id: "j", status_url: "/jobs/j" }),
		getJob: vi.fn().mockResolvedValue(job),
		cancelJob: vi.fn().mockResolvedValue(job),
		listProjects: vi.fn().mockResolvedValue([{ project: "Nomzamo", run_count: 2 }]),
	};
}

describe("RunStep", () => {
	it("lists what is missing and does not allow a start", () => {
		render(<RunStep draft={newDraft()} client={client()} onFinished={() => {}} />);

		expect(screen.getByText("Add the places of the houses on the Network step.")).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Start the study" })).toBeDisabled();
	});

	it("starts the study with the whole request and offers the answer when it is done", async () => {
		const fake = client();
		const onFinished = vi.fn();
		render(<RunStep draft={readyDraft()} client={fake} onFinished={onFinished} />);
		expect(screen.getByText("Everything needed is filled in.")).toBeInTheDocument();
		fireEvent.change(screen.getByLabelText("Name of this run"), { target: { value: "Try 2" } });
		fireEvent.click(screen.getByRole("button", { name: "Start the study" }));
		fireEvent.click(await screen.findByRole("button", { name: "See the answer" }));

		expect(fake.startStudy.mock.calls[0][0]).toMatchObject({ project: "Nomzamo", run_name: "Try 2" });
		expect(onFinished).toHaveBeenCalledWith("r9");
	});

	it("saves the run under the project that was typed, and under the community name until then", async () => {
		const fake = client();
		render(<RunStep draft={readyDraft()} client={fake} onFinished={() => {}} />);
		expect(screen.getByLabelText("Project (one per community)")).toHaveValue("Nomzamo");
		expect(await screen.findByText("This project has 2 saved runs.")).toBeInTheDocument();
		fireEvent.change(screen.getByLabelText("Project (one per community)"), { target: { value: "Second village" } });
		fireEvent.click(screen.getByRole("button", { name: "Start the study" }));

		await waitFor(() => expect(fake.startStudy).toHaveBeenCalled());
		expect(fake.startStudy.mock.calls[0][0]).toMatchObject({ project: "Second village" });
	});

	it("will not start without a project name", () => {
		render(<RunStep draft={readyDraft()} client={client()} onFinished={() => {}} />);
		fireEvent.change(screen.getByLabelText("Project (one per community)"), { target: { value: " " } });

		expect(screen.getByRole("button", { name: "Start the study" })).toBeDisabled();
	});

	it("shows the reason when the study fails", async () => {
		render(<RunStep draft={readyDraft()} client={client({ job_id: "j", status: "failed", message: "", run_id: null, error: "ValueError: bad" })} onFinished={() => {}} />);
		fireEvent.click(screen.getByRole("button", { name: "Start the study" }));

		expect(await screen.findByRole("alert")).toHaveTextContent("The study could not run: ValueError: bad");
	});

	it("will not start a run with a blank name, and blocks a second start while one is running", async () => {
		const running = client({ job_id: "j", status: "running", message: "Building the village.", run_id: null, error: null });
		render(<RunStep draft={readyDraft()} client={running} onFinished={() => {}} />);
		fireEvent.change(screen.getByLabelText("Name of this run"), { target: { value: "  " } });
		expect(screen.getByRole("button", { name: "Start the study" })).toBeDisabled();
		fireEvent.change(screen.getByLabelText("Name of this run"), { target: { value: "ok" } });
		fireEvent.click(screen.getByRole("button", { name: "Start the study" }));

		await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Building the village."));
		expect(screen.getByRole("button", { name: "Start the study" })).toBeDisabled();
	});

	it("offers a Stop button only while a study runs, and sends the stop to the server", async () => {
		const running = client({ job_id: "j", status: "running", message: "Sizing.", run_id: null, error: null });
		render(<RunStep draft={readyDraft()} client={running} onFinished={() => {}} />);
		expect(screen.queryByRole("button", { name: "Stop the study" })).toBeNull();
		fireEvent.click(screen.getByRole("button", { name: "Start the study" }));
		fireEvent.click(await screen.findByRole("button", { name: "Stop the study" }));

		await waitFor(() => expect(running.cancelJob).toHaveBeenCalledWith("j"));
		expect(screen.getByRole("status")).toHaveTextContent("Stopping the study.");
	});

	it("says nothing was saved when the study ends cancelled, and allows a new start", async () => {
		const stopped = client({ job_id: "j", status: "cancelled", message: "", run_id: null, error: null });
		render(<RunStep draft={readyDraft()} client={stopped} onFinished={() => {}} />);
		fireEvent.click(screen.getByRole("button", { name: "Start the study" }));

		expect(await screen.findByText("The study was stopped. Nothing was saved.")).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Start the study" })).toBeEnabled();
		expect(screen.queryByRole("button", { name: "See the answer" })).toBeNull();
	});
});
