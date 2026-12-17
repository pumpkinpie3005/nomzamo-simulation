// Every setting the page starts with lives here, each labelled like the Python defaults.
export const API_URL_DEFAULT = "http://localhost:8000"; // PLACEHOLDER: where the API runs; override with VITE_API_URL
export const JOB_POLL_MILLISECONDS = 1500; // CONVENTION: how often the page asks how a job is going
export const TOTAL_SHARE_PERCENT = 100; // CONVENTION: cohort shares always add up to the whole village
export const SHARE_STEP_PERCENT = 1; // CONVENTION: sliders move one percent at a time
export const FIRST_COHORT_NAME = "Typical house"; // PLACEHOLDER: name of the starting cohort
export const COHORT_PANEL_WATTS = 50; // PLACEHOLDER: starting panel size of a new cohort
export const COHORT_BATTERY_WATT_HOURS = 90; // PLACEHOLDER: starting battery of a new cohort
export const FRIDGE_PERCENT = 15; // PLACEHOLDER: houses that own a fridge, at the start
export const TV_PERCENT = 40; // PLACEHOLDER: houses that own a TV, at the start
export const DIVERSITY_DEFAULT = 0.5; // PLACEHOLDER: both sliders start in the middle, as in the Python defaults
export const HOUSE_COUNT_DEFAULT = 400; // PLACEHOLDER: Nomzamo has about 400 households
export const DAY_COUNT_DEFAULT = 365; // CONVENTION: one full year
export const SEED_DEFAULT = 1; // CONVENTION: a fixed seed so a run repeats exactly
export const COMMUNITY_NAME_DEFAULT = "Nomzamo"; // PLACEHOLDER: the first community
export const START_DATE_DEFAULT = "2026-01-01"; // PLACEHOLDER: first day of the run
