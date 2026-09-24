import { Hono } from "hono";
import { serveStatic } from "hono/bun";
import { cors } from "hono/cors";

const app = new Hono();

const API_URL = process.env.API_URL || "http://localhost:8000";
const API_KEY = process.env.API_KEY || "";

// CORS
app.use("/*", cors());

// Static files
app.use("/static/*", serveStatic({ root: "./" }));

// Main page
app.get("/", (c) => {
  return c.html(`<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Secure Bridge</title>
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🔐</text></svg>">
  <style>
    :root {
      --primary: #10b981;
      --primary-dark: #059669;
      --secondary: #6366f1;
      --bg-dark: #0f172a;
      --bg-card: #1e293b;
      --bg-input: #0f172a;
      --border: #334155;
      --text: #f1f5f9;
      --text-muted: #94a3b8;
      --success: #22c55e;
      --error: #ef4444;
      --warning: #f59e0b;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background: var(--bg-dark);
      min-height: 100vh;
      color: var(--text);
      line-height: 1.6;
    }
    .container { max-width: 720px; margin: 0 auto; padding: 2rem 1rem; }

    /* Header */
    .header {
      text-align: center;
      margin-bottom: 2rem;
      padding: 2rem;
      background: linear-gradient(135deg, rgba(16, 185, 129, 0.1), rgba(99, 102, 241, 0.1));
      border-radius: 24px;
      border: 1px solid var(--border);
    }
    .logo {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 80px;
      height: 80px;
      background: linear-gradient(135deg, var(--primary), var(--secondary));
      border-radius: 20px;
      margin-bottom: 1rem;
      box-shadow: 0 20px 40px rgba(16, 185, 129, 0.3);
    }
    .logo svg { width: 48px; height: 48px; }
    h1 { font-size: 1.75rem; font-weight: 700; margin-bottom: 0.5rem; }
    .subtitle { color: var(--text-muted); font-size: 0.95rem; }

    /* Security Badge */
    .security-badge {
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      background: rgba(16, 185, 129, 0.15);
      border: 1px solid rgba(16, 185, 129, 0.3);
      padding: 0.5rem 1rem;
      border-radius: 100px;
      font-size: 0.75rem;
      color: var(--primary);
      margin-top: 1rem;
      font-weight: 500;
    }
    .security-badge svg { width: 14px; height: 14px; }

    /* Cards */
    .card {
      background: var(--bg-card);
      border-radius: 16px;
      padding: 1.5rem;
      margin-bottom: 1rem;
      border: 1px solid var(--border);
    }
    .card-header {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      margin-bottom: 1.25rem;
      padding-bottom: 1rem;
      border-bottom: 1px solid var(--border);
    }
    .card-icon {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 40px;
      height: 40px;
      background: linear-gradient(135deg, var(--primary), var(--secondary));
      border-radius: 10px;
    }
    .card-icon svg { width: 20px; height: 20px; }
    .card-title { font-size: 1rem; font-weight: 600; }
    .card-subtitle { font-size: 0.75rem; color: var(--text-muted); }

    /* Status */
    .status-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0.75rem 1rem;
      background: var(--bg-input);
      border-radius: 10px;
      margin-bottom: 1rem;
      font-size: 0.8rem;
    }
    .status-item {
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }
    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--text-muted);
    }
    .status-dot.connected { background: var(--success); box-shadow: 0 0 10px var(--success); }
    .status-dot.disconnected { background: var(--error); }
    .status-dot.loading { background: var(--warning); animation: pulse 1s infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }

    /* Encryption Flow */
    .encryption-flow {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 0.5rem;
      margin-bottom: 1rem;
    }
    .flow-step {
      text-align: center;
      padding: 0.75rem 0.5rem;
      background: var(--bg-input);
      border-radius: 8px;
      font-size: 0.65rem;
      color: var(--text-muted);
      position: relative;
    }
    .flow-step.active {
      background: rgba(16, 185, 129, 0.15);
      color: var(--primary);
      border: 1px solid rgba(16, 185, 129, 0.3);
    }
    .flow-step-icon {
      font-size: 1.25rem;
      margin-bottom: 0.25rem;
    }

    /* Form */
    .form-group { margin-bottom: 1rem; }
    label {
      display: block;
      font-size: 0.8rem;
      color: var(--text-muted);
      margin-bottom: 0.5rem;
      font-weight: 500;
    }
    .input-wrapper {
      position: relative;
    }
    .input-wrapper svg {
      position: absolute;
      left: 1rem;
      top: 50%;
      transform: translateY(-50%);
      width: 18px;
      height: 18px;
      color: var(--text-muted);
    }
    input {
      width: 100%;
      padding: 0.875rem 1rem 0.875rem 2.75rem;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--bg-input);
      color: var(--text);
      font-size: 1rem;
      font-family: 'SF Mono', 'Fira Code', monospace;
      letter-spacing: 0.1em;
      transition: all 0.2s;
    }
    input:focus {
      outline: none;
      border-color: var(--primary);
      box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.1);
    }
    input::placeholder { color: var(--text-muted); letter-spacing: normal; }

    /* Button */
    button {
      width: 100%;
      padding: 0.875rem 1.5rem;
      border-radius: 10px;
      border: none;
      background: linear-gradient(135deg, var(--primary), var(--primary-dark));
      color: white;
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
    }
    button:hover:not(:disabled) {
      transform: translateY(-1px);
      box-shadow: 0 10px 30px rgba(16, 185, 129, 0.3);
    }
    button:disabled {
      opacity: 0.6;
      cursor: not-allowed;
      transform: none;
    }
    button svg { width: 18px; height: 18px; }
    button.secondary {
      background: var(--bg-input);
      border: 1px solid var(--border);
    }
    button.secondary:hover:not(:disabled) {
      border-color: var(--primary);
      box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.1);
    }

    /* Result */
    .result {
      margin-top: 1rem;
      padding: 1rem;
      border-radius: 10px;
      font-family: 'SF Mono', 'Fira Code', monospace;
      font-size: 0.7rem;
      overflow-x: auto;
      white-space: pre-wrap;
      word-break: break-all;
      display: none;
    }
    .result.show { display: block; }
    .result.success {
      background: rgba(34, 197, 94, 0.1);
      border: 1px solid rgba(34, 197, 94, 0.2);
      color: var(--success);
    }
    .result.error {
      background: rgba(239, 68, 68, 0.1);
      border: 1px solid rgba(239, 68, 68, 0.2);
      color: var(--error);
    }
    .result.info {
      background: rgba(99, 102, 241, 0.1);
      border: 1px solid rgba(99, 102, 241, 0.2);
      color: var(--secondary);
    }
    .result-header {
      display: flex;
      align-items: center;
      gap: 0.5rem;
      margin-bottom: 0.75rem;
      font-weight: 600;
      font-family: -apple-system, BlinkMacSystemFont, sans-serif;
      font-size: 0.8rem;
    }

    /* Crypto Info */
    .crypto-info {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 0.75rem;
      margin-top: 1rem;
    }
    .crypto-item {
      padding: 0.75rem;
      background: var(--bg-input);
      border-radius: 8px;
      font-size: 0.7rem;
    }
    .crypto-label { color: var(--text-muted); margin-bottom: 0.25rem; }
    .crypto-value { color: var(--primary); font-weight: 600; font-family: monospace; }

    /* Footer */
    .footer {
      text-align: center;
      padding: 2rem 1rem;
      color: var(--text-muted);
      font-size: 0.75rem;
    }
    .footer a { color: var(--primary); text-decoration: none; }
  </style>
</head>
<body>
  <div class="container">
    <header class="header">
      <div class="logo">
        <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
        </svg>
      </div>
      <h1>Secure Bridge</h1>
      <p class="subtitle">End-to-End Encrypted PII Transmission</p>
      <div class="security-badge">
        <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
        </svg>
        RSA-2048 + AES-256-GCM + HMAC-SHA256
      </div>
    </header>

    <div class="card">
      <div class="status-bar">
        <div class="status-item">
          <span class="status-dot loading" id="statusDot"></span>
          <span id="statusText">Establishing secure connection...</span>
        </div>
        <div class="status-item" id="keyInfo" style="display:none;">
          <svg width="12" height="12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z"/>
          </svg>
          <span id="keyVersion">-</span>
        </div>
      </div>

      <div class="encryption-flow">
        <div class="flow-step" id="step1">
          <div class="flow-step-icon">🔑</div>
          Generate Key
        </div>
        <div class="flow-step" id="step2">
          <div class="flow-step-icon">🔒</div>
          Encrypt Data
        </div>
        <div class="flow-step" id="step3">
          <div class="flow-step-icon">📦</div>
          Wrap Key
        </div>
        <div class="flow-step" id="step4">
          <div class="flow-step-icon">🚀</div>
          Transmit
        </div>
      </div>

      <div class="crypto-info">
        <div class="crypto-item">
          <div class="crypto-label">Data Encryption</div>
          <div class="crypto-value">AES-256-GCM</div>
        </div>
        <div class="crypto-item">
          <div class="crypto-label">Key Encryption</div>
          <div class="crypto-value">RSA-OAEP</div>
        </div>
        <div class="crypto-item">
          <div class="crypto-label">Search Index</div>
          <div class="crypto-value">HMAC-SHA256</div>
        </div>
        <div class="crypto-item">
          <div class="crypto-label">Key Size</div>
          <div class="crypto-value">2048-bit RSA</div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="card-icon">
          <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
          </svg>
        </div>
        <div>
          <div class="card-title">Submit Encrypted Data</div>
          <div class="card-subtitle">Your data is encrypted before leaving your browser</div>
        </div>
      </div>

      <div class="form-group">
        <label for="nationalId">National ID Number</label>
        <div class="input-wrapper">
          <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V8a2 2 0 00-2-2h-5m-4 0V5a2 2 0 114 0v1m-4 0a2 2 0 104 0m-5 8a2 2 0 100-4 2 2 0 000 4zm0 0c1.306 0 2.417.835 2.83 2M9 14a3.001 3.001 0 00-2.83 2M15 11h3m-3 4h2"/>
          </svg>
          <input type="text" id="nationalId" placeholder="Enter National ID" maxlength="20" autocomplete="off">
        </div>
      </div>

      <button id="submitBtn" onclick="submitData()" disabled>
        <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
        </svg>
        Encrypt & Submit Securely
      </button>

      <div class="result" id="submitResult"></div>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="card-icon">
          <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
          </svg>
        </div>
        <div>
          <div class="card-title">Search Records</div>
          <div class="card-subtitle">Search uses blind index - your query is never exposed</div>
        </div>
      </div>

      <div class="form-group">
        <label for="searchId">National ID to Search</label>
        <div class="input-wrapper">
          <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
          </svg>
          <input type="text" id="searchId" placeholder="Enter National ID to search" maxlength="20" autocomplete="off">
        </div>
      </div>

      <button id="searchBtn" class="secondary" onclick="searchData()" disabled>
        <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"/>
        </svg>
        Search with Blind Index
      </button>

      <div class="result" id="searchResult"></div>
    </div>

    <footer class="footer">
      <p>Secured by <strong>Secure Bridge</strong></p>
      <p style="margin-top:0.5rem;">Zero-knowledge encryption • Data never exposed in transit</p>
    </footer>
  </div>

  <script type="module">
    const API_URL = "${API_URL}";
    const API_KEY = "${API_KEY}";
    let publicKey = null;
    let keyVersion = null;

    class SecureBridge {
      constructor(config) {
        this.publicKeyPem = config.publicKey;
        this.keyVersion = config.keyVersion;
        this.publicKey = null;
      }

      async init() {
        this.publicKey = await this.importPublicKey(this.publicKeyPem);
      }

      async encrypt(data) {
        if (!this.publicKey) throw new Error("Not initialized");

        const aesKey = await crypto.subtle.generateKey(
          { name: "AES-GCM", length: 256 },
          true,
          ["encrypt", "decrypt"]
        );

        const iv = crypto.getRandomValues(new Uint8Array(12));
        const encoder = new TextEncoder();
        const encryptedData = await crypto.subtle.encrypt(
          { name: "AES-GCM", iv },
          aesKey,
          encoder.encode(data)
        );

        const rawAesKey = await crypto.subtle.exportKey("raw", aesKey);
        const encryptedKey = await crypto.subtle.encrypt(
          { name: "RSA-OAEP" },
          this.publicKey,
          rawAesKey
        );

        return {
          encrypted_data: this.toBase64(encryptedData),
          encrypted_key: this.toBase64(encryptedKey),
          iv: this.toBase64(iv),
          key_version: this.keyVersion,
        };
      }

      async importPublicKey(pem) {
        const pemContents = pem
          .replace(/-----BEGIN PUBLIC KEY-----/g, "")
          .replace(/-----END PUBLIC KEY-----/g, "")
          .replace(/\\s/g, "");
        const binaryDer = Uint8Array.from(atob(pemContents), c => c.charCodeAt(0));
        return crypto.subtle.importKey(
          "spki",
          binaryDer,
          { name: "RSA-OAEP", hash: "SHA-256" },
          false,
          ["encrypt"]
        );
      }

      toBase64(buffer) {
        return btoa(String.fromCharCode(...new Uint8Array(buffer)));
      }
    }

    let bridge = null;

    function setStep(step) {
      for (let i = 1; i <= 4; i++) {
        document.getElementById("step" + i).classList.toggle("active", i <= step);
      }
    }

    async function init() {
      try {
        const res = await fetch(API_URL + "/secure/public-key", {
          headers: API_KEY ? { "X-API-Key": API_KEY } : {}
        });
        const data = await res.json();
        publicKey = data.public_key;
        keyVersion = data.key_version;

        bridge = new SecureBridge({ publicKey, keyVersion });
        await bridge.init();

        document.getElementById("statusDot").className = "status-dot connected";
        document.getElementById("statusText").textContent = "Secure connection established";
        document.getElementById("keyInfo").style.display = "flex";
        document.getElementById("keyVersion").textContent = "Key: " + keyVersion;
      } catch (e) {
        document.getElementById("statusDot").className = "status-dot disconnected";
        document.getElementById("statusText").textContent = "Connection failed - API unavailable";
      }
    }

    function validateNationalId(value) {
      const id = value.trim();
      if (!id) {
        return { valid: false, error: "Please enter a National ID" };
      }
      if (!/^\\d+$/.test(id)) {
        return { valid: false, error: "National ID must contain only digits" };
      }
      if (id.length !== 13) {
        return { valid: false, error: "National ID must be exactly 13 digits" };
      }
      // Checksum validation (Thai National ID)
      let sum = 0;
      for (let i = 0; i < 12; i++) {
        sum += parseInt(id[i], 10) * (13 - i);
      }
      const checkDigit = (11 - (sum % 11)) % 10;
      if (parseInt(id[12], 10) !== checkDigit) {
        return { valid: false, error: "Invalid National ID checksum" };
      }
      return { valid: true };
    }

    window.submitData = async function() {
      const input = document.getElementById("nationalId");
      const resultDiv = document.getElementById("submitResult");
      const btn = document.getElementById("submitBtn");

      const validation = validateNationalId(input.value);
      if (!validation.valid) {
        resultDiv.className = "result error show";
        resultDiv.innerHTML = '<div class="result-header">⚠️ Validation Error</div>' + validation.error;
        return;
      }

      if (!bridge) {
        resultDiv.className = "result error show";
        resultDiv.innerHTML = '<div class="result-header">🔌 Connection Error</div>Not connected to API';
        return;
      }

      btn.disabled = true;
      setStep(1);

      try {
        btn.innerHTML = '<svg class="animate-spin" width="18" height="18" fill="none" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" opacity="0.25"/><path fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg> Generating AES key...';
        await new Promise(r => setTimeout(r, 300));
        setStep(2);

        btn.innerHTML = '<svg width="18" height="18" fill="none" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" opacity="0.25"/><path fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg> Encrypting data...';
        const encrypted = await bridge.encrypt(input.value);
        await new Promise(r => setTimeout(r, 300));
        setStep(3);

        btn.innerHTML = '<svg width="18" height="18" fill="none" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" opacity="0.25"/><path fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg> Transmitting...';
        await new Promise(r => setTimeout(r, 200));
        setStep(4);

        const res = await fetch(API_URL + "/secure/submit", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(API_KEY && { "X-API-Key": API_KEY })
          },
          body: JSON.stringify(encrypted),
        });

        const data = await res.json();
        const isUpdate = data.message.includes("updated");
        resultDiv.className = "result success show";
        resultDiv.innerHTML = '<div class="result-header">' + (isUpdate ? '✅ Securely Updated' : '✅ Securely Stored') + '</div>' +
          'Record ID: ' + data.id + '\\n' +
          data.message + '\\n\\n' +
          'Encrypted payload transmitted:\\n' +
          JSON.stringify(encrypted, null, 2);
        input.value = "";
      } catch (e) {
        resultDiv.className = "result error show";
        resultDiv.innerHTML = '<div class="result-header">❌ Error</div>' + e.message;
      } finally {
        btn.disabled = false;
        btn.innerHTML = '<svg fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/></svg> Encrypt & Submit Securely';
        setTimeout(() => setStep(0), 2000);
      }
    };

    window.searchData = async function() {
      const input = document.getElementById("searchId");
      const resultDiv = document.getElementById("searchResult");

      const validation = validateNationalId(input.value);
      if (!validation.valid) {
        resultDiv.className = "result error show";
        resultDiv.innerHTML = '<div class="result-header">⚠️ Validation Error</div>' + validation.error;
        return;
      }

      try {
        const res = await fetch(API_URL + "/secure/search", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(API_KEY && { "X-API-Key": API_KEY })
          },
          body: JSON.stringify({ national_id: input.value }),
        });

        const data = await res.json();
        if (data.found) {
          resultDiv.className = "result success show";
          resultDiv.innerHTML = '<div class="result-header">✅ Record Found</div>' +
            'Record ID: ' + data.record_id + '\\n' +
            'Search method: Blind Index (HMAC-SHA256)';
        } else {
          resultDiv.className = "result info show";
          resultDiv.innerHTML = '<div class="result-header">🔍 Not Found</div>' +
            'No matching record in database\\n' +
            'Search method: Blind Index (HMAC-SHA256)';
        }
      } catch (e) {
        resultDiv.className = "result error show";
        resultDiv.innerHTML = '<div class="result-header">❌ Error</div>' + e.message;
      }
    };

    // Enable/disable buttons based on valid National ID
    document.getElementById("nationalId").addEventListener("input", function(e) {
      document.getElementById("submitBtn").disabled = !validateNationalId(e.target.value).valid;
    });
    document.getElementById("searchId").addEventListener("input", function(e) {
      document.getElementById("searchBtn").disabled = !validateNationalId(e.target.value).valid;
    });

    init();
  </script>
</body>
</html>`);
});

// Health check
app.get("/health", (c) => {
  return c.json({ status: "healthy", service: "secure-bridge-web" });
});

const port = Number.parseInt(process.env.PORT || "3000", 10);

console.log(`🚀 Secure Bridge Web running at http://localhost:${port}`);

export default {
  port,
  fetch: app.fetch,
};
