"""Token encryption utilities using Fernet symmetric encryption."""

from cryptography.fernet import Fernet, InvalidToken

from src.utils.logging import get_logger

logger = get_logger(__name__)


def encrypt_token(token: str, encryption_key: str) -> str:
    """Encrypt a plaintext token string.

    Args:
        token: The plaintext token to encrypt.
        encryption_key: A Fernet-compatible base64-encoded key.

    Returns:
        The encrypted token as a UTF-8 string.
    """
    f = Fernet(encryption_key.encode())
    return f.encrypt(token.encode()).decode()


def decrypt_token(encrypted: str, encryption_key: str) -> str:
    """Decrypt an encrypted token string.

    Args:
        encrypted: The encrypted token string.
        encryption_key: The same Fernet key used for encryption.

    Returns:
        The decrypted plaintext token.

    Raises:
        InvalidToken: If the key is wrong or data is corrupted.
    """
    f = Fernet(encryption_key.encode())
    return f.decrypt(encrypted.encode()).decode()
