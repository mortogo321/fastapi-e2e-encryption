/** Encrypts a text so that only the API can read it. Works in every browser of the last year. */

/** Part of the message, so that nobody can use a message for something else */
export type Purpose = "save" | "search";

/** The answer of GET /api/public-key */
export interface PublicKey {
  key_id: string;
  public_key: string;
}

/** What the API gets. The API decrypts it in api/app/messages.py. */
export interface EncryptedText {
  key_id: string;
  encrypted_key: string;
  iv: string;
  encrypted_data: string;
}

export async function encrypt(
  text: string,
  purpose: Purpose,
  publicKey: PublicKey,
): Promise<EncryptedText> {
  const encoder = new TextEncoder();
  const rsaKey = await crypto.subtle.importKey(
    "spki",
    Uint8Array.fromBase64(publicKey.public_key),
    { name: "RSA-OAEP", hash: "SHA-256" },
    false,
    ["wrapKey"],
  );
  // RSA is only for short data, so it encrypts a new AES key, and that key encrypts the text
  const aesKey = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, [
    "encrypt",
  ]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const [encryptedKey, encryptedData] = await Promise.all([
    crypto.subtle.wrapKey("raw", aesKey, rsaKey, "RSA-OAEP"),
    crypto.subtle.encrypt(
      { name: "AES-GCM", iv, additionalData: encoder.encode(purpose) },
      aesKey,
      encoder.encode(text),
    ),
  ]);
  return {
    key_id: publicKey.key_id,
    encrypted_key: new Uint8Array(encryptedKey).toBase64(),
    iv: iv.toBase64(),
    encrypted_data: new Uint8Array(encryptedData).toBase64(),
  };
}
