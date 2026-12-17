import { fireEvent, render, screen } from "@testing-library/react";
import { HouseFilesButton } from "./HouseFilesButton";

const job = (status: string, error: string | null = null) => ({ job_id: "j5", status, message: "", run_id: null, error });

function client(statuses: object[]) {
	const getJob = vi.fn();
	statuses.forEach((status) => getJob.mockResolvedValueOnce(status));
	return {
		startHouseFiles: vi.fn().mockResolvedValue({ job_id: "j5", status_url: "/jobs/j5" }),
		getJob,
		houseFilesUrl: (runId: string) => `http://x/runs/${runId}/houses.zip`,
	};
}

describe("HouseFilesButton", () => {
	it("starts the house files for the run and offers the zip when the job is done", async () => {
		const fake = client([job("done")]);
		render(<HouseFilesButton runId="r1" client={fake} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the zip of every house" }));

		expect(await screen.findByRole("link", { name: "Download the zip of every house" })).toHaveAttribute("href", "http://x/runs/r1/houses.zip");
		expect(fake.startHouseFiles).toHaveBeenCalledWith("r1");
	});

	it("says in its own words when the house files fail", async () => {
		render(<HouseFilesButton runId="r1" client={client([job("failed", "Out of memory.")])} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the zip of every house" }));

		expect(await screen.findByRole("alert")).toHaveTextContent("The house files could not be made: Out of memory.");
	});

	it("warns that the study is repeated while the files are written", async () => {
		render(<HouseFilesButton runId="r1" client={client([job("running"), job("running")])} />);
		fireEvent.click(screen.getByRole("button", { name: "Make the zip of every house" }));

		expect(await screen.findByText(/This repeats the study/)).toBeInTheDocument();
	});
});
