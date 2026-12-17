import { renderHook, waitFor } from "@testing-library/react";
import { useProjects } from "./useProjects";

describe("useProjects", () => {
	it("returns the projects the server lists", async () => {
		const client = { listProjects: vi.fn().mockResolvedValue([{ project: "A", run_count: 1 }]) };
		const { result } = renderHook(() => useProjects(client));

		expect(result.current).toEqual([]);
		await waitFor(() => expect(result.current).toEqual([{ project: "A", run_count: 1 }]));
	});

	it("returns no suggestions when the server cannot be asked", async () => {
		const client = { listProjects: vi.fn().mockRejectedValue(new Error("down")) };
		const { result } = renderHook(() => useProjects(client));
		await waitFor(() => expect(client.listProjects).toHaveBeenCalled());

		expect(result.current).toEqual([]);
	});
});
