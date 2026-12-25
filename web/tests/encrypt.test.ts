import { expect, test } from "bun:test";
import { encrypt } from "../src/encrypt";
import { decrypt, PUBLIC_KEY } from "./api";

test("the API can decrypt the text", async () => {
  const message = await encrypt("๑๒๓ 456", "save", PUBLIC_KEY);
  expect(message.key_id).toBe(PUBLIC_KEY.key_id);
  expect(await decrypt(message, "save")).toBe("๑๒๓ 456");
});

test("a message works for one purpose only", async () => {
  const message = await encrypt("123", "search", PUBLIC_KEY);
  await expect(decrypt(message, "save")).rejects.toThrow();
});

test("the same text looks different every time", async () => {
  const first = await encrypt("123", "save", PUBLIC_KEY);
  const second = await encrypt("123", "save", PUBLIC_KEY);
  for (const field of ["encrypted_key", "iv", "encrypted_data"] as const) {
    expect(first[field]).not.toBe(second[field]);
  }
});
