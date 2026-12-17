import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { ReportButton } from "./ReportButton";

function clientWith(statuses: object[]) {
	const getJob = vi.fn();
	statuses.forEach((status) => getJob.mockResolvedValueOnce(status));
	return {
		startReport: vi.fn().mockResolvedValue({ job_id: "j9", status_url: "/jobs/j9" }),
		getJob,
		reportUrl: (runId: string) => `http://x/runs/${runId}/report.xlsx`,
	};
}

const job = (status: string, error: string | null = null) => ({ job_id: "j9", status, message: "", run_id: null, error });

describe("ReportButton", () => {
	it("offers the download link once the server says the report is written", async () => {
		const client = clientWith([job("running"), job("done")]);
		render(<ReportButton runId="r1" client={client} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the Excel report" }));

		expect(client.startReport).toHaveBeenCalledWith("r1");
		expect(await screen.findByRole("link", { name: "Download the Excel report" }, { timeout: 4000 })).toHaveAttribute("href", "http://x/runs/r1/report.xlsx");
		expect(client.getJob).toHaveBeenCalledWith("j9");
	});

	it("shows the reason when the report fails", async () => {
		render(<ReportButton runId="r1" client={clientWith([job("failed", "No disk space.")])} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the Excel report" }));

		expect(await screen.findByRole("alert")).toHaveTextContent("The report could not be made: No disk space.");
		expect(screen.queryByRole("link")).toBeNull();
	});

	it("says the report was not written when the job was cancelled without a reason", async () => {
		render(<ReportButton runId="r1" client={clientWith([job("cancelled")])} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the Excel report" }));

		expect(await screen.findByRole("alert")).toHaveTextContent("The report could not be made: The report was not written.");
	});

	it("uses a general sentence when the problem has no message", async () => {
		const client = clientWith([]);
		client.startReport.mockRejectedValueOnce("odd");
		render(<ReportButton runId="r1" client={client} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the Excel report" }));

		expect(await screen.findByRole("alert")).toHaveTextContent("The report could not be made: Something went wrong.");
	});

	it("shows a plain sentence when the server cannot be reached, and can be tried again", async () => {
		const client = clientWith([]);
		client.startReport.mockRejectedValueOnce(new Error("The server could not be reached."));
		render(<ReportButton runId="r1" client={client} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the Excel report" }));

		await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("The server could not be reached."));
		expect(screen.getByRole("button", { name: "Make the Excel report" })).toBeEnabled();
	});

	it("keeps the button disabled while the report is being written", async () => {
		render(<ReportButton runId="r1" client={clientWith([job("running"), job("running")])} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the Excel report" }));

		expect(await screen.findByText(/Writing the report/)).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Make the Excel report" })).toBeDisabled();
	});
});
