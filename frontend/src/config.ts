import { API_URL_DEFAULT } from "./defaults";

// The API address: set VITE_API_URL when the page is built for a server, otherwise the local default is used.
export const API_URL: string = import.meta.env.VITE_API_URL ?? API_URL_DEFAULT;
