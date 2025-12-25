import { beforeAll, describe, expect, test } from "bun:test";
import { SecureBridge } from "./secure-bridge";

// Test RSA key pair (2048-bit for testing)
const TEST_PUBLIC_KEY = `-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA0Z3VS5JJcds3xfn/ygWy
F8PbnGy0AHB7SZ1HxET2GqhPRQHk/HS4Qf/rbXN6B1K9rjNLMJixg8E9G6lOJes7
oHTS5jMk9pOi7j7gHd2RPRQ8oJjhFKGL/VquDwYKzBpRSQ6UD/kXiSzDFR0E7Dqf
Wxrk0u0Xq1tGy7D8TqRr2L0Gx2rGNt5Lcm6bVKKR+HxH5pXxuN0HXx5FZHueDEQE
DQxHNRQ6L7fJPvrcMBdqrQ28X0y66jqB7wF+B7wLwNj8zHOpVdYzYfT6fv9X5wNK
QEw8LSDoGjd9C9RZa5h07HrGEXnypFkTM9w7qOm0GvEI7bJ6U5dXcEvKPKMEfXFR
MwIDAQAB
-----END PUBLIC KEY-----`;

describe("SecureBridge", () => {
  let bridge: SecureBridge;

  beforeAll(async () => {
    bridge = new SecureBridge({
      publicKey: TEST_PUBLIC_KEY,
      keyVersion: "v1",
    });
    await bridge.init();
  });

  test("should encrypt data and return proper payload structure", async () => {
    const nationalId = "1234567890123";
    const result = await bridge.encrypt(nationalId);

    expect(result).toHaveProperty("encrypted_data");
    expect(result).toHaveProperty("encrypted_key");
    expect(result).toHaveProperty("iv");
    expect(result).toHaveProperty("key_version");
    expect(result.key_version).toBe("v1");
  });

  test("should produce different ciphertext for same input (randomized)", async () => {
    const nationalId = "1234567890123";
    const result1 = await bridge.encrypt(nationalId);
    const result2 = await bridge.encrypt(nationalId);

    expect(result1.encrypted_data).not.toBe(result2.encrypted_data);
    expect(result1.encrypted_key).not.toBe(result2.encrypted_key);
    expect(result1.iv).not.toBe(result2.iv);
  });

  test("should throw error if not initialized", async () => {
    const uninitBridge = new SecureBridge({ publicKey: TEST_PUBLIC_KEY });

    expect(uninitBridge.encrypt("test")).rejects.toThrow("SecureBridge not initialized");
  });

  test("should handle empty string", async () => {
    const result = await bridge.encrypt("");
    expect(result.encrypted_data).toBeDefined();
  });

  test("should handle unicode characters", async () => {
    const result = await bridge.encrypt("สวัสดี-日本語-🔐");
    expect(result.encrypted_data).toBeDefined();
  });
});
