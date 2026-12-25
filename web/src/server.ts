import { createApp } from "./app";

const { API_URL = "http://localhost:8000", API_KEY } = process.env;
if (!API_KEY) {
  throw new Error("API_KEY is missing. `make up` writes one to the file .env.");
}

export default { port: 3000, fetch: createApp(API_URL, API_KEY).fetch };
