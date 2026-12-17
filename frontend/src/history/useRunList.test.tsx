import { act, renderHook, waitFor } from "@testing-library/react";
import { useRunList } from "./useRunList";

const listing = (name: string) => ({ run_id: name, name, created_at: "", software_version: "", headline: null });

describe("useRunList", () => {
	it("loads the runs of the project", async () => {
		const client = { listRuns: vi.fn().mockResolvedValue([listing("a")]) };
		const { result } = renderHook(() => useRunList(client, "P"));

		expect(result.current.state).toEqual({ phase: "loading" });
		await waitFor(() => expect(result.current.state).toEqual({ phase: "ready", runs: [listing("a")] }));
		expect(client.listRuns).toHaveBeenCalledWith("P");
	});

	it("says in a sentence when the list cannot be loaded", async () => {
		const client = { listRuns: vi.fn().mockRejectedValue(new Error("The server could not be reached.")) };
		const { result } = renderHook(() => useRunList(client, "P"));

		await waitFor(() => expect(result.current.state).toEqual({ phase: "failed", error: "The server could not be reached." }));
	});

	it("uses a general sentence for a problem without a message", async () => {
		const client = { listRuns: vi.fn().mockRejectedValue("odd") };
		const { result } = renderHook(() => useRunList(client, "P"));

		await waitFor(() => expect(result.current.state).toEqual({ phase: "failed", error: "Something went wrong." }));
	});

	it("loads again on reload and shows loading while another project loads", async () => {
		const client = { listRuns: vi.fn().mockResolvedValueOnce([listing("a")]).mockResolvedValueOnce([listing("b")]) };
		const { result, rerender } = renderHook(({ project }) => useRunList(client, project), { initialProps: { project: "P" } });
		await waitFor(() => expect(result.current.state.phase).toBe("ready"));
		act(() => result.current.reload());
		await waitFor(() => expect(result.current.state).toEqual({ phase: "ready", runs: [listing("b")] }));
		client.listRuns.mockReturnValue(new Promise(() => {}));
		rerender({ project: "Q" });

		expect(client.listRuns).toHaveBeenLastCalledWith("Q");
		expect(result.current.state).toEqual({ phase: "loading" });
	});
});
