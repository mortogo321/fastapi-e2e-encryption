import { afterAll, beforeEach, expect, spyOn, test } from "bun:test";
import { createApp } from "../src/app";

/** What the API got */
let requests: { method: string; path: string; headers: Headers; body: string }[] = [];
let answer = () => Response.json({});

const api = Bun.serve({
  port: 0,
  async fetch(request) {
    const { method, url, headers } = request;
    requests.push({ method, path: new URL(url).pathname, headers, body: await request.text() });
    return answer();
  },
});
const app = createApp(api.url.origin, "secret");

beforeEach(() => {
  requests = [];
  answer = () => Response.json({});
});
afterAll(() => api.stop());

const post = (path: string, body: string, headers = {}) =>
  app.request(path, {
    method: "POST",
    body,
    headers: { "Content-Type": "application/json", ...headers },
  });

test("adds the API key, and does not pass on other headers", async () => {
  answer = () => Response.json({ created: true });

  const response = await post("/api/records", '{"iv":"abc"}', {
    "X-API-Key": "from the browser",
    Cookie: "session=1",
  });

  expect(await response.json()).toEqual({ created: true });
  const [request] = requests;
  expect(request).toMatchObject({ method: "POST", path: "/api/records", body: '{"iv":"abc"}' });
  expect(request?.headers.get("X-API-Key")).toBe("secret");
  expect(request?.headers.get("Content-Type")).toBe("application/json");
  expect(request?.headers.has("Cookie")).toBeFalse();
});

test("passes on the errors of the API", async () => {
  answer = () => Response.json({ detail: "Not valid" }, { status: 422 });
  const response = await post("/api/records/search", "{}");
  expect(response.status).toBe(422);
  expect(await response.json()).toEqual({ detail: "Not valid" });
});

test("passes on only what the page needs", async () => {
  for (const path of ["/docs", "/openapi.json", "/api/other", "/api/records", "/api/../docs"]) {
    expect((await app.request(path)).status).toBe(404);
  }
  expect((await app.request("/api/records", { method: "DELETE" })).status).toBe(404);
  expect(requests).toEqual([]);
});

test("refuses a message that is too long", async () => {
  const response = await post("/api/records", "x".repeat(10_001));
  expect(response.status).toBe(413);
  expect(await response.json()).toEqual({ detail: "The message is too long" });
  expect(requests).toEqual([]);
});

test("says so if the API does not answer", async () => {
  const log = spyOn(console, "error").mockImplementation(() => {});
  // Nothing listens on port 1
  const response = await createApp("http://127.0.0.1:1", "secret").request("/api/public-key");
  expect(response.status).toBe(502);
  expect(await response.json()).toEqual({
    detail: "The API does not answer. Please try again later.",
  });
  expect(log).toHaveBeenCalledTimes(1);
  log.mockRestore();
});

test("the page can only use its own files and this server", async () => {
  const policy = (await app.request("/health")).headers.get("Content-Security-Policy");
  expect(policy).toContain("default-src 'none'; script-src 'self';");
  expect(policy).toContain("connect-src 'self';");
});
