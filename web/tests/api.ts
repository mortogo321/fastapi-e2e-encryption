import type { EncryptedText, PublicKey, Purpose } from "../src/encrypt";

const keyPair = await crypto.subtle.generateKey(
  {
    name: "RSA-OAEP",
    modulusLength: 3072,
    publicExponent: new Uint8Array([1, 0, 1]),
    hash: "SHA-256",
  },
  true,
  ["wrapKey", "unwrapKey"],
);
const spki = await crypto.subtle.exportKey("spki", keyPair.publicKey);

/** What GET /api/public-key returns */
export const PUBLIC_KEY: PublicKey = {
  key_id: "test",
  public_key: new Uint8Array(spki).toBase64(),
};

/** Does the same as the API in api/app/messages.py */
export async function decrypt(message: EncryptedText, purpose: Purpose): Promise<string> {
  const aesKey = await crypto.subtle.unwrapKey(
    "raw",
    Uint8Array.fromBase64(message.encrypted_key),
    keyPair.privateKey,
    "RSA-OAEP",
    "AES-GCM",
    false,
    ["decrypt"],
  );
  const text = await crypto.subtle.decrypt(
    {
      name: "AES-GCM",
      iv: Uint8Array.fromBase64(message.iv),
      additionalData: new TextEncoder().encode(purpose),
    },
    aesKey,
    Uint8Array.fromBase64(message.encrypted_data),
  );
  return new TextDecoder().decode(text);
}
