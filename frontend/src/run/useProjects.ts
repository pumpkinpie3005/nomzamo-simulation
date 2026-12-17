import { useEffect, useState } from "react";
import type { ApiClient } from "../api/ApiClient";
import type { ProjectListing } from "../api/types";

// The projects that already have saved runs. They are only suggestions, so a failure just means no suggestions.
export function useProjects(client: Pick<ApiClient, "listProjects">): ProjectListing[] {
	const [projects, setProjects] = useState<ProjectListing[]>([]);

	useEffect(() => {
		let current = true; // the page may be gone before the answer arrives
		client
			.listProjects()
			.then((listing) => current && setProjects(listing))
			.catch(() => undefined); // suggestions are optional, so a problem is not shown
		return () => {
			current = false;
		};
	}, [client]);

	return projects;
}
