from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""

    if not password:
        raise ValueError("Password must not be empty.")

    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a plaintext password against an Argon2 hash."""

    if not plain_password or not hashed_password:
        return False

    try:
        return password_hasher.verify(hashed_password, plain_password)
    except VerificationError, InvalidHashError:
        return False
