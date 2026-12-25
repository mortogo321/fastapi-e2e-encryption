import { beforeEach, expect, test } from "bun:test";
import { Window } from "happy-dom";
import type { EncryptedText, Purpose } from "../src/encrypt";
import { decrypt, PUBLIC_KEY } from "./api";

const NATIONAL_ID = "1234567890121";
const RECORD = { id: "0193f3e2-7b1c-7abc-8def-0123456789ab", created_at: "2026-12-26T01:00:00Z" };

/** What left the page: first the address, and then the message, if there is one */
let requests: [path: string, message?: EncryptedText][] = [];
/** What the API returns for a message */
let answer = () => Response.json({});

const html = await Bun.file(`${import.meta.dir}/../src/page/index.html`).text();
const { document } = new Window({ url: "http://localhost:3000/" });
document.body.innerHTML = html.slice(html.indexOf("<main>"), html.indexOf("</body>"));

Object.assign(globalThis, {
  document,
  isSecureContext: true,
  fetch: async (path: string, { body }: RequestInit) => {
    requests.push(body ? [path, JSON.parse(String(body))] : [path]);
    return body ? answer() : Response.json(PUBLIC_KEY);
  },
});
await import("../src/page/page");

const text = (selector: string) => document.querySelector(selector)?.textContent;

/** Clicks a button, and returns what the page then says */
async function press(purpose: Purpose, nationalId = NATIONAL_ID) {
  const input = document.querySelector("input");
  const button = document.querySelector<"button">(`button[value="${purpose}"]` as "button");
  if (!input || !button) throw new Error("The page has no such button");
  input.value = nationalId;
  button.click();
  while (button.disabled) await Bun.sleep(1);
  return text("output");
}

beforeEach(() => {
  requests = [];
});

test("saves an ID", async () => {
  answer = () => Response.json({ record: RECORD, created: true });
  expect(await press("save")).toBe(`Saved as record ${RECORD.id}.`);

  answer = () => Response.json({ record: RECORD, created: false });
  expect(await press("save")).toStartWith(`This ID is already record ${RECORD.id}, saved on `);
});

test("searches for an ID", async () => {
  answer = () => Response.json({ record: null });
  expect(await press("search")).toBe("There is no record with this ID.");

  answer = () => Response.json({ record: RECORD });
  expect(await press("search")).toStartWith(`Found record ${RECORD.id}, saved on `);
});

test("sends the ID only encrypted, and shows what it sent", async () => {
  answer = () => Response.json({ record: null });
  await press("search");

  const [[keyPath], [searchPath, message]] = requests as [[string], [string, EncryptedText]];
  expect([keyPath, searchPath]).toEqual(["/api/public-key", "/api/records/search"]);
  expect(JSON.stringify(requests)).not.toContain(NATIONAL_ID);
  expect(await decrypt(message, "search")).toBe(NATIONAL_ID);
  expect(JSON.parse(text("pre") ?? "")).toEqual(message);
});

test("shows an error of the API, and then works again", async () => {
  answer = () => Response.json({ detail: "This is not valid" }, { status: 422 });
  expect(await press("save")).toBe("This is not valid");
  expect(document.querySelector("output")?.className).toBe("error");

  answer = () => Response.json({ record: null });
  expect(await press("search")).toBe("There is no record with this ID.");
  expect(document.querySelector("output")?.className).toBe("");
});

test("sends nothing without an ID", async () => {
  await press("save", "");
  expect(requests).toEqual([]);
});
