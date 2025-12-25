import base64
import hashlib
import hmac


def compute_blind_index(data: str, hmac_key: bytes) -> str:
    """
    Compute a blind index using HMAC-SHA256.

    This creates a deterministic hash that can be used for exact-match
    searches without exposing the plaintext. The same input always
    produces the same output (unlike randomized encryption).
    """
    digest = hmac.new(
        hmac_key,
        data.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    return base64.b64encode(digest).decode()
