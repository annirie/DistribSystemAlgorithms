import hashlib
import secrets

def sha256_hex(data: str) -> str:
    """Generates an SHA-256 hash."""
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

def generate_secret() -> str:
    """Generates a 32-byte cryptographic secret in hex format."""
    return secrets.token_hex(16)