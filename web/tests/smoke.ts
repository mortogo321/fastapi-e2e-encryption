/** Uses the running site like the page does: make smoke */

import { deepEqual, equal, match, ok } from "node:assert/strict";
import { encrypt, type Purpose } from "../src/encrypt";

const SITE = "http://localhost:3000";
// The example on the page
const NATIONAL_ID = "1-2345-67890-12-1";

async function open(path: string, options?: RequestInit) {
  const response = await fetch(SITE + path, options);
  ok(response.ok, `${path}: ${response.status} ${response.statusText}`);
  return response;
}

async function send(path: string, purpose: Purpose) {
  const publicKey = await (await open("/api/public-key")).json();
  const body = JSON.stringify(await encrypt(NATIONAL_ID, purpose, publicKey));
  const headers = { "Content-Type": "application/json" };
  return (await open(path, { method: "POST", headers, body })).json();
}

const page = await (await open("/")).text();
const [, script] = page.match(/<script[^>]* src="\.(\/[^"]+\.js)"/) ?? [];
ok(script, "The page has no script");
match((await open(script)).headers.get("Content-Type") ?? "", /javascript/);

const { record: before } = await send("/api/records/search", "search");
// CI starts this again after it has changed the data key. The ID must still be there.
if (process.argv.includes("--saved")) {
  ok(before, "The record of the last time is gone");
}
const { record, created } = await send("/api/records", "save");
equal(created, before === null);
deepEqual(record, before ?? record);
deepEqual((await send("/api/records/search", "search")).record, record);

console.log(`Everything works. The ID is in record ${record.id}.`);
