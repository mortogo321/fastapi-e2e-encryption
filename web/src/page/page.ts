import { type EncryptedText, encrypt, type PublicKey, type Purpose } from "../encrypt";

interface SavedRecord {
  id: string;
  created_at: string;
}

function find<T extends Element>(selector: string): T {
  const element = document.querySelector<T>(selector);
  if (!element) {
    throw new Error(`There is no ${selector} in the page`);
  }
  return element;
}

const form = find<HTMLFormElement>("form");
const input = find<HTMLInputElement>("input");
const buttons = document.querySelectorAll("button");
const output = find<HTMLOutputElement>("output");
const details = find<HTMLDetailsElement>("details");

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, { ...options, cache: "no-store" });
  const answer = await response.json();
  if (!response.ok) {
    throw new Error(answer.detail);
  }
  return answer;
}

function send<T>(path: string, message: EncryptedText): Promise<T> {
  const headers = { "Content-Type": "application/json" };
  return request(path, { method: "POST", headers, body: JSON.stringify(message) });
}

const describe = ({ id, created_at }: SavedRecord) =>
  `record ${id}, saved on ${new Date(created_at).toLocaleString()}`;

/** Returns the text to show */
async function run(purpose: Purpose, nationalId: string): Promise<string> {
  if (!globalThis.isSecureContext) {
    throw new Error("Browsers can encrypt only on pages with HTTPS, or on localhost.");
  }
  // Every time, because the API can change its key while the page is open
  const publicKey = await request<PublicKey>("/api/public-key");
  const message = await encrypt(nationalId, purpose, publicKey);
  find("pre").textContent = JSON.stringify(message, null, 2);
  details.hidden = false;

  if (purpose === "save") {
    const { record, created } = await send<{ record: SavedRecord; created: boolean }>(
      "/api/records",
      message,
    );
    return created ? `Saved as record ${record.id}.` : `This ID is already ${describe(record)}.`;
  }
  const { record } = await send<{ record: SavedRecord | null }>("/api/records/search", message);
  return record ? `Found ${describe(record)}.` : "There is no record with this ID.";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const purpose = (event.submitter as HTMLButtonElement).value as Purpose;
  for (const button of buttons) {
    button.disabled = true;
  }
  details.hidden = true;
  output.className = "";
  output.textContent = "";
  try {
    output.textContent = await run(purpose, input.value);
  } catch (error) {
    output.className = "error";
    output.textContent = (error as Error).message;
  } finally {
    for (const button of buttons) {
      button.disabled = false;
    }
  }
});
