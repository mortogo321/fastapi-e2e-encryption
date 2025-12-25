# Scenario B: Data Leak Incident Response

## Problem Statement

A security audit reveals that a developer accidentally logged the "Decrypted National ID" into our Cloud Logging system (e.g., CloudWatch/Stackdriver) for the past 24 hours.

**Question**: As a Tech Senior Backend Developer, what are your immediate actions? How do you remediate the leak, and what technical controls would you implement to prevent this from happening again?

---

## Immediate Response Plan (First 4 Hours)

### Hour 1: Containment

#### 1.1 Stop the Bleeding
```bash
# Immediately deploy a hotfix to remove the logging statement
git revert <commit-hash>  # or
git cherry-pick <fix-commit>

# Emergency deployment
kubectl rollout restart deployment/uppass-api
```

#### 1.2 Disable Log Access
```bash
# Restrict access to affected log groups immediately
aws logs put-resource-policy \
  --policy-name emergency-lockdown \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Deny",
      "Principal": "*",
      "Action": "logs:GetLogEvents",
      "Resource": "arn:aws:logs:*:*:log-group:/uppass/api/*"
    }]
  }'
```

#### 1.3 Preserve Evidence
```bash
# Export affected logs for forensic analysis before deletion
aws logs create-export-task \
  --task-name "incident-$(date +%Y%m%d)" \
  --log-group-name "/uppass/api" \
  --from $(date -d '24 hours ago' +%s000) \
  --to $(date +%s000) \
  --destination "s3://uppass-forensics-bucket/incidents/"
```

### Hour 2: Assessment

#### 2.1 Identify Scope
```sql
-- Determine affected records (if we logged with record IDs)
SELECT COUNT(DISTINCT id) as affected_records
FROM national_id_records
WHERE created_at >= NOW() - INTERVAL '24 hours'
   OR updated_at >= NOW() - INTERVAL '24 hours';
```

#### 2.2 Document Timeline
```markdown
## Incident Timeline
- T-24h: Problematic code deployed (commit: abc123)
- T-0h: Issue discovered during security audit
- T+15m: Hotfix deployed
- T+30m: Log access restricted
- T+1h: Forensic export completed
```

### Hour 3-4: Remediation

#### 3.1 Purge Sensitive Logs
```python
# Script to identify and delete log entries containing PII
import boto3
import re

logs_client = boto3.client('logs')
NATIONAL_ID_PATTERN = r'\b\d{13}\b'  # Thai National ID pattern

def purge_pii_logs(log_group: str, start_time: int, end_time: int):
    """Delete log events containing PII patterns."""

    # Note: CloudWatch doesn't support selective deletion
    # We must delete entire log streams or use Log Group retention

    # Set aggressive retention for affected period
    logs_client.put_retention_policy(
        logGroupName=log_group,
        retentionInDays=1  # Minimum to force deletion
    )

    # After 24 hours, restore normal retention
    # This is a workaround - actual implementation may vary by cloud provider
```

#### 3.2 Rotate Affected Credentials
```bash
# Generate new HMAC key for blind indexing
python -c "import secrets; print(secrets.token_urlsafe(32))" > new_hmac_key.txt

# Update in secrets manager
aws secretsmanager update-secret \
  --secret-id uppass/hmac-key \
  --secret-string file://new_hmac_key.txt
```

---

## Notification Requirements

### Internal Notification (Immediate)
1. **Security Team**: Full incident details
2. **Engineering Lead**: Technical remediation plan
3. **Legal/Compliance**: Regulatory implications
4. **Management**: Business impact summary

### External Notification (If Required by Law)
- **PDPA (Thailand)**: Notify affected individuals within 72 hours
- **GDPR (if applicable)**: Notify supervisory authority within 72 hours

---

## Technical Controls to Prevent Recurrence

### 1. Structured Logging with PII Filtering

```python
# src/logging/secure_logger.py
import re
import logging
from typing import Any

class PIIFilter(logging.Filter):
    """Filter that redacts PII from log messages."""

    # Patterns for sensitive data
    PATTERNS = [
        (r'\b\d{13}\b', '[REDACTED_NATIONAL_ID]'),           # Thai National ID
        (r'\b\d{9}\b', '[REDACTED_SSN]'),                     # US SSN
        (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[REDACTED_EMAIL]'),
        (r'\b\d{16}\b', '[REDACTED_CARD]'),                   # Credit card
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        if hasattr(record, 'msg'):
            record.msg = self._redact(str(record.msg))
        if hasattr(record, 'args') and record.args:
            record.args = tuple(
                self._redact(str(arg)) if isinstance(arg, str) else arg
                for arg in record.args
            )
        return True

    def _redact(self, text: str) -> str:
        for pattern, replacement in self.PATTERNS:
            text = re.sub(pattern, replacement, text)
        return text

# Configure logging
def setup_secure_logging():
    logger = logging.getLogger()
    pii_filter = PIIFilter()

    for handler in logger.handlers:
        handler.addFilter(pii_filter)
```

### 2. Static Analysis in CI/CD

> Current CI uses Ruff and MyPy. Add security scanning as shown below.

```yaml
# .gitlab-ci.yml - Add to lint stage
security:scan:
  stage: lint
  image: python:3.12-slim
  before_script:
    - cd api
    - pip install --no-cache-dir bandit semgrep
  script:
    # Custom scanner for PII logging
    - |
      grep -rn "logger\.\(info\|debug\|warning\|error\)" src/ | \
      grep -E "(national_id|ssn|email|password|secret)" && \
      echo "ERROR: Potential PII logging detected!" && exit 1 || true

    # Bandit security scanner
    - bandit -r src/ -ll

    # Semgrep for custom rules
    - semgrep --config=p/python --config=../.semgrep/pii-rules.yml src/
```

### 3. Custom Semgrep Rules for PII Detection

```yaml
# .semgrep/pii-rules.yml
rules:
  - id: no-pii-logging
    patterns:
      - pattern-either:
          - pattern: logger.$METHOD(..., $VAR, ...)
          - pattern: logging.$METHOD(..., $VAR, ...)
          - pattern: print(..., $VAR, ...)
      - metavariable-regex:
          metavariable: $VAR
          regex: '.*(national_id|ssn|password|secret|token|key).*'
    message: "Potential PII logging detected. Use structured logging with redaction."
    severity: ERROR
    languages: [python]
```

### 4. Runtime Protection with Sensitive Data Types

```python
# api/src/types/sensitive.py
from dataclasses import dataclass

@dataclass
class SensitiveString:
    """A string type that never exposes its value in logs or repr."""

    _value: str

    def __repr__(self) -> str:
        return "[REDACTED]"

    def __str__(self) -> str:
        return "[REDACTED]"

    def get_value(self) -> str:
        """Explicit method to access the actual value."""
        return self._value

# Usage in code
class NationalId(SensitiveString):
    """National ID that cannot be accidentally logged."""
    pass

# This will print "[REDACTED]" instead of the actual value
national_id = NationalId("1234567890123")
logger.info(f"Processing: {national_id}")  # Safe!
```

> Note: Current implementation uses Pydantic validation in `api/src/schemas.py`:
> ```python
> def validate_thai_national_id(value: str) -> str:
>     """Validate Thai National ID (13 digits with checksum)."""
> ```

### 5. Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: no-pii-logging
        name: Check for PII in logging statements
        entry: bash -c 'grep -rn "logger\." --include="*.py" | grep -E "(national_id|password|secret)" && exit 1 || exit 0'
        language: system
        pass_filenames: false

  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.7
    hooks:
      - id: bandit
        args: ["-ll", "-r"]
```

### 6. Audit Logging for Decryption Events

```python
# src/audit/logger.py
from datetime import datetime
from typing import Optional
import hashlib

class AuditLogger:
    """Secure audit logging for sensitive operations."""

    async def log_decryption(
        self,
        record_id: str,
        user_id: str,
        reason: str,
        ip_address: str,
    ) -> None:
        """Log decryption event WITHOUT logging the decrypted data."""

        audit_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": "DECRYPTION",
            "record_id": record_id,
            "user_id": user_id,
            "reason": reason,
            "ip_address": self._hash_ip(ip_address),  # Hash IP for privacy
            "success": True,
        }

        # Send to separate, restricted audit log
        await self._write_audit_log(audit_entry)

    def _hash_ip(self, ip: str) -> str:
        """Hash IP address for privacy while maintaining uniqueness."""
        return hashlib.sha256(ip.encode()).hexdigest()[:16]
```

### 7. Log Access Controls

```yaml
# AWS IAM Policy for log access
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:GetLogEvents",
        "logs:FilterLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:log-group:/uppass/*",
      "Condition": {
        "Bool": {
          "aws:MultiFactorAuthPresent": "true"
        },
        "IpAddress": {
          "aws:SourceIp": ["10.0.0.0/8"]  # VPN only
        }
      }
    }
  ]
}
```

---

## Prevention Checklist

| Control | Priority | Status |
|---------|----------|--------|
| PII Filter in logging pipeline | Critical | ☐ |
| Static analysis in CI/CD | Critical | ☐ |
| Pre-commit hooks | High | ☐ |
| SensitiveString type wrapper | High | ☐ |
| Semgrep custom rules | High | ☐ |
| Audit logging (without PII) | High | ☐ |
| Log access IAM restrictions | Medium | ☐ |
| Developer security training | Medium | ☐ |
| Quarterly security audits | Medium | ☐ |

---

## Summary

### Immediate Actions (First 4 Hours)
1. **Deploy hotfix** to remove logging statement
2. **Restrict log access** to security team only
3. **Export logs** for forensic analysis
4. **Purge PII** from logging systems
5. **Notify stakeholders** per regulatory requirements

### Long-term Controls
1. **PII Filter** - Runtime redaction in logging pipeline
2. **Static Analysis** - Catch issues before deployment
3. **Type Safety** - SensitiveString prevents accidental exposure
4. **Access Control** - Restrict who can view logs
5. **Audit Trail** - Track all decryption events securely
