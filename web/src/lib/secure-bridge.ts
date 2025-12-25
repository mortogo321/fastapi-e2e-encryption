/**
 * UpPass Secure Bridge - E2E Encryption Library
 * Implements hybrid encryption (RSA + AES-256-GCM) for secure PII transmission
 */

export interface EncryptedPayload {
  encrypted_data: string;
  encrypted_key: string;
  iv: string;
  key_version?: string;
}

export interface SecureBridgeConfig {
  publicKey: string;
  keyVersion?: string;
}

export class SecureBridge {
  private publicKey: CryptoKey | null = null;
  private publicKeyPem: string;
  private keyVersion?: string;

  constructor(config: SecureBridgeConfig) {
    this.publicKeyPem = config.publicKey;
    this.keyVersion = config.keyVersion;
  }

  /**
   * Initialize the bridge by importing the public key
   */
  async init(): Promise<void> {
    this.publicKey = await this.importPublicKey(this.publicKeyPem);
  }

  /**
   * Encrypt sensitive data using hybrid encryption
   * 1. Generate transient AES-256 key
   * 2. Encrypt payload with AES-256-GCM
   * 3. Encrypt AES key with RSA-OAEP
   */
  async encrypt(data: string): Promise<EncryptedPayload> {
    if (!this.publicKey) {
      throw new Error("SecureBridge not initialized. Call init() first.");
    }

    // Generate transient AES-256 key
    const aesKey = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, [
      "encrypt",
      "decrypt",
    ]);

    // Generate random IV (96 bits for GCM)
    const iv = crypto.getRandomValues(new Uint8Array(12));

    // Encrypt the payload with AES-GCM
    const encoder = new TextEncoder();
    const encodedData = encoder.encode(data);
    const encryptedData = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, aesKey, encodedData);

    // Export AES key for RSA encryption
    const rawAesKey = await crypto.subtle.exportKey("raw", aesKey);

    // Encrypt the AES key with RSA-OAEP
    const encryptedKey = await crypto.subtle.encrypt(
      { name: "RSA-OAEP" },
      this.publicKey,
      rawAesKey,
    );

    return {
      encrypted_data: this.arrayBufferToBase64(encryptedData),
      encrypted_key: this.arrayBufferToBase64(encryptedKey),
      iv: this.arrayBufferToBase64(iv),
      key_version: this.keyVersion,
    };
  }

  /**
   * Import PEM-encoded RSA public key
   */
  private async importPublicKey(pem: string): Promise<CryptoKey> {
    const pemContents = pem
      .replace(/-----BEGIN PUBLIC KEY-----/g, "")
      .replace(/-----END PUBLIC KEY-----/g, "")
      .replace(/\s/g, "");

    const binaryDer = this.base64ToArrayBuffer(pemContents);

    return crypto.subtle.importKey(
      "spki",
      binaryDer,
      { name: "RSA-OAEP", hash: "SHA-256" },
      false,
      ["encrypt"],
    );
  }

  private arrayBufferToBase64(buffer: ArrayBuffer | Uint8Array): string {
    const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
    let binary = "";
    for (let i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
  }

  private base64ToArrayBuffer(base64: string): ArrayBuffer {
    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes.buffer;
  }
}

export default SecureBridge;
