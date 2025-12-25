# Scenario A: Key Rotation Strategy

## Problem Statement

We need to rotate our Data Encryption Keys (DEK) annually for compliance. However, we have millions of encrypted records in the database.

**Challenge**: Design a zero-downtime strategy to migrate these millions of records to the new key. How does the system know which key to use for decryption during the transition period?

---

## Solution: Key Versioning with Envelope Encryption

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Key Hierarchy                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────┐     ┌─────────────┐     ┌─────────────┐       │
│   │   KEK v1    │     │   KEK v2    │     │   KEK v3    │       │
│   │  (Master)   │     │  (Master)   │     │  (Master)   │       │
│   └──────┬──────┘     └──────┬──────┘     └──────┬──────┘       │
│          │                   │                   │               │
│          ▼                   ▼                   ▼               │
│   ┌─────────────┐     ┌─────────────┐     ┌─────────────┐       │
│   │   DEK v1    │     │   DEK v2    │     │   DEK v3    │       │
│   │  (Data)     │     │  (Data)     │     │  (Data)     │       │
│   └─────────────┘     └─────────────┘     └─────────────┘       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Database Schema with Key Versioning

```sql
CREATE TABLE national_id_records (
    id UUID PRIMARY KEY,

    -- Encrypted data (randomized encryption)
    encrypted_data TEXT NOT NULL,
    encryption_iv VARCHAR(32) NOT NULL,
    encryption_key TEXT NOT NULL,  -- DEK encrypted with KEK

    -- Blind index for searching
    blind_index VARCHAR(64) NOT NULL,

    -- KEY VERSIONING - Critical for rotation
    key_version VARCHAR(16) NOT NULL DEFAULT 'v1',

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Index for efficient key version queries during migration
CREATE INDEX idx_key_version ON national_id_records(key_version);
```

### Key Management Implementation

```python
class KeyManager:
    """Manages multiple key versions for zero-downtime rotation."""

    def __init__(self):
        self._keys: Dict[str, KeyPair] = {}
        self._current_version: str = "v1"

    def add_key(self, version: str, private_key: bytes, public_key: bytes):
        """Register a key pair with its version."""
        self._keys[version] = KeyPair(private_key, public_key, version)

    def get_key_for_decryption(self, version: str) -> KeyPair:
        """Get the specific key version for decrypting old records."""
        if version not in self._keys:
            raise KeyNotFoundError(f"Key version {version} not available")
        return self._keys[version]

    def get_current_key(self) -> KeyPair:
        """Get the current key for new encryptions."""
        return self._keys[self._current_version]

    def rotate_to(self, new_version: str):
        """Switch new encryptions to use the new key version."""
        if new_version not in self._keys:
            raise KeyNotFoundError(f"Key version {new_version} not registered")
        self._current_version = new_version
```

### Zero-Downtime Migration Strategy

#### Phase 1: Preparation (No Downtime)

1. **Generate new key pair** (v2) and store securely in HSM/Vault
2. **Deploy new key** to all application servers
3. **Register v2** in KeyManager alongside v1

```python
# Both keys are now available
key_manager.add_key("v1", old_private_key, old_public_key)
key_manager.add_key("v2", new_private_key, new_public_key)
```

#### Phase 2: Dual-Write Period (No Downtime)

1. **Switch new writes to v2**:
```python
key_manager.rotate_to("v2")  # New records use v2
```

2. **Reads continue working** - System checks `key_version` column:
```python
async def decrypt_record(record: NationalIdRecord) -> str:
    # Get the correct key based on record's version
    key = key_manager.get_key_for_decryption(record.key_version)
    return decrypt(record.encrypted_data, key)
```

#### Phase 3: Background Migration (No Downtime)

Run a background job to re-encrypt old records:

```python
async def migrate_records_batch(batch_size: int = 1000):
    """Migrate records from v1 to v2 in batches."""

    while True:
        # Get batch of old records
        records = await db.execute(
            select(NationalIdRecord)
            .where(NationalIdRecord.key_version == "v1")
            .limit(batch_size)
            .with_for_update(skip_locked=True)  # Avoid locking issues
        )

        if not records:
            break

        for record in records:
            # Decrypt with old key
            old_key = key_manager.get_key_for_decryption("v1")
            plaintext = decrypt(record.encrypted_data, old_key)

            # Re-encrypt with new key
            new_key = key_manager.get_current_key()  # v2
            new_encrypted = encrypt(plaintext, new_key)

            # Update record
            record.encrypted_data = new_encrypted.data
            record.encryption_iv = new_encrypted.iv
            record.encryption_key = new_encrypted.wrapped_key
            record.key_version = "v2"
            record.updated_at = datetime.utcnow()

        await db.commit()

        # Rate limiting to avoid overloading database
        await asyncio.sleep(0.1)
```

#### Phase 4: Cleanup (No Downtime)

1. **Verify all records migrated**:
```sql
SELECT COUNT(*) FROM national_id_records WHERE key_version = 'v1';
-- Should return 0
```

2. **Remove old key** from active deployment (keep in secure archive for audit)

3. **Update configuration** to only allow v2

### Migration Monitoring Dashboard

```sql
-- Migration progress query
SELECT
    key_version,
    COUNT(*) as record_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
FROM national_id_records
GROUP BY key_version
ORDER BY key_version;
```

### Timeline Example

| Phase | Duration | Action | Downtime |
|-------|----------|--------|----------|
| 1 | Day 1 | Generate & deploy v2 key | None |
| 2 | Day 2 | Switch new writes to v2 | None |
| 3 | Days 3-30 | Background migration | None |
| 4 | Day 31 | Verify & cleanup v1 | None |

### Key Considerations

1. **HSM/Vault Integration**: Store master keys in hardware security modules
2. **Key Backup**: Maintain encrypted backups of old keys for disaster recovery
3. **Audit Trail**: Log all key operations for compliance
4. **Rollback Plan**: Keep v1 key accessible until migration verified
5. **Encryption at Rest**: Database encryption provides additional layer

### Blind Index Rotation

The HMAC blind index also needs rotation with a new HMAC key:

```python
async def rotate_blind_index(record, old_hmac_key, new_hmac_key):
    # Decrypt the national ID
    plaintext = decrypt(record.encrypted_data, ...)

    # Compute new blind index
    new_index = hmac_sha256(plaintext, new_hmac_key)

    record.blind_index = new_index
```

---

## Summary

The key rotation strategy uses **key versioning** stored alongside each record to enable:

1. **Zero-downtime rotation** - Old and new keys coexist
2. **Gradual migration** - Background job re-encrypts at a controlled pace
3. **Automatic key selection** - System reads `key_version` to pick correct key
4. **Compliance adherence** - Annual rotation with full audit trail
