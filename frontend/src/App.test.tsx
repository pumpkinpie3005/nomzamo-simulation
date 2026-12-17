import { fireEvent, render, screen } from "@testing-library/react";
import saved from "../../backend/tests/fixtures/frontend_summary.json";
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

	it("shows the Community fields and keeps what was typed when moving between steps", () => {
		render(<App />);
		fireEvent.change(screen.getByLabelText("Number of households"), { target: { value: "123" } });
		fireEvent.click(screen.getByRole("button", { name: /Households/ }));
		fireEvent.click(screen.getByRole("button", { name: /Community/ }));

		expect(screen.getByLabelText("Number of households")).toHaveValue(123);
	});

	it("lists a problem in plain words as soon as the draft has one", () => {
		render(<App />);
		fireEvent.change(screen.getByLabelText("Community name"), { target: { value: "" } });

		expect(screen.getByRole("alert")).toHaveTextContent("Give the community a name.");
	});

	it("shows no problem list for a good draft and shows the Households step", () => {
		render(<App />);
		fireEvent.click(screen.getByRole("button", { name: /Households/ }));

		expect(screen.queryByRole("alert")).toBeNull();
		expect(screen.getByText("Daily routine diversity")).toBeInTheDocument();
	});

	it("shows the Network step, and a sample village keeps the household count in step", () => {
		render(<App />);
		fireEvent.click(screen.getByRole("button", { name: /Network/ }));
		fireEvent.click(screen.getByRole("button", { name: /Use a sample village of 400 houses/ }));

		expect(screen.getByText("400 houses have a place.")).toBeInTheDocument();
		fireEvent.click(screen.getByRole("button", { name: /Community/ }));
		expect(screen.getByLabelText("Number of households")).toHaveValue(400);
	});

	it("shows the Prices step and lists a bad price as a problem", () => {
		render(<App />);
		fireEvent.click(screen.getByRole("button", { name: /Prices/ }));
		fireEvent.change(screen.getByLabelText("Price of solar energy"), { target: { value: "-2" } });

		expect(screen.getByRole("alert")).toHaveTextContent("The price of solar energy cannot be below 0.");
	});

	it("runs a study from the Run step and moves to the Answer step when it is seen", async () => {
		const client = {
			startStudy: vi.fn().mockResolvedValue({ job_id: "j", status_url: "/jobs/j" }),
			getJob: vi.fn().mockResolvedValue({ job_id: "j", status: "done", message: "", run_id: "r7", error: null }),
			cancelJob: vi.fn(),
			listProjects: vi.fn().mockResolvedValue([]),
			listRuns: vi.fn(),
			renameRun: vi.fn(),
			deleteRun: vi.fn(),
			getRun: vi.fn().mockResolvedValue({ run_id: "r7", project: "p", name: "n", created_at: "", software_version: "", settings: {}, summary: saved }),
			startReport: vi.fn(),
			startHouseFiles: vi.fn(),
			houseFilesUrl: (runId: string) => `http://x/runs/${runId}/houses.zip`,
			reportUrl: (runId: string) => `http://x/runs/${runId}/report.xlsx`,
		};
		render(<App client={client} />);
		fireEvent.click(screen.getByRole("button", { name: /Network/ }));
		fireEvent.click(screen.getByRole("button", { name: /Use a sample village/ }));
		fireEvent.click(screen.getByLabelText(/Every house is joined to one centre/));
		fireEvent.click(screen.getByRole("button", { name: /Run$/ }));
		fireEvent.click(screen.getByRole("button", { name: "Start the study" }));
		fireEvent.click(await screen.findByRole("button", { name: "See the answer" }));

		expect(await screen.findByText(/^Linking does not pay/)).toBeInTheDocument();
		expect(client.getRun).toHaveBeenCalledWith("r7");
		expect(client.startStudy.mock.calls[0][0].houses).toHaveLength(400);
	});

	it("opens a past run on the Answer step", async () => {
		const client = {
			startStudy: vi.fn(),
			getJob: vi.fn(),
			cancelJob: vi.fn(),
			listProjects: vi.fn().mockResolvedValue([]),
			listRuns: vi.fn().mockResolvedValue([{ run_id: "old1", name: "Earlier", created_at: "2026-12-17T10:00:00+00:00", software_version: "0.1.0", headline: null }]),
			renameRun: vi.fn(),
			deleteRun: vi.fn(),
			getRun: vi.fn().mockResolvedValue({ run_id: "old1", project: "Nomzamo", name: "Earlier", created_at: "", software_version: "", settings: {}, summary: saved }),
			startReport: vi.fn(),
			startHouseFiles: vi.fn(),
			houseFilesUrl: (runId: string) => `http://x/runs/${runId}/houses.zip`,
			reportUrl: (runId: string) => `http://x/runs/${runId}/report.xlsx`,
		};
		render(<App client={client} />);
		fireEvent.click(screen.getByRole("button", { name: /Past runs/ }));
		fireEvent.click(await screen.findByRole("button", { name: "Open Earlier" }));

		expect(await screen.findByText(/^Linking does not pay/)).toBeInTheDocument();
		expect(client.listRuns).toHaveBeenCalledWith("Nomzamo");
		expect(client.getRun).toHaveBeenCalledWith("old1");
	});

	it("says to run a study first when the Answer step is opened early", () => {
		render(<App />);
		fireEvent.click(screen.getByRole("button", { name: /Answer/ }));

		expect(screen.getByText("Run a study first.")).toBeInTheDocument();
	});
});
