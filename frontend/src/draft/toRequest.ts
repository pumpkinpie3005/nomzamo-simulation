import { toCosts, toSettings } from "./toSettings";
import type { StudyDraft } from "./types";

// The whole request the API expects for POST /studies (StudyRequest in the backend).
export function toRequest(draft: StudyDraft, project: string, runName: string) {
	return {
		project,
		run_name: runName,
		settings: toSettings(draft),
		costs: toCosts(draft),
		bus_voltage_volts: draft.busVoltageVolts,
		houses: draft.houses.map((house) => ({
			label: house.label,
			latitude: house.latitude,
			longitude: house.longitude,
			cohort: house.cohort,
		})),
		layouts: draft.layouts.map((layout) => ({
			name: layout.name,
			kind: layout.kind,
			...(layout.links === null ? {} : { links: layout.links }),
		})),
	};
}
