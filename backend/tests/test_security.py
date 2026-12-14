from app.core.security import hash_password, verify_password


def test_hash_password_returns_argon2_hash() -> None:
    password = "RootAI_TestPassword_123!"

    hashed_password = hash_password(password)

    assert hashed_password.startswith("$argon2id$")
    assert hashed_password != password


def test_hash_password_generates_unique_hashes() -> None:
    password = "RootAI_TestPassword_123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash


def test_verify_password_with_correct_password() -> None:
    password = "RootAI_TestPassword_123!"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_verify_password_with_incorrect_password() -> None:
    hashed_password = hash_password("CorrectPassword_123!")

    assert verify_password("WrongPassword_123!", hashed_password) is False


def test_verify_password_with_invalid_hash() -> None:
    assert verify_password("SomePassword_123!", "invalid-hash") is False


def test_verify_password_with_empty_password() -> None:
    hashed_password = hash_password("SomePassword_123!")

    assert verify_password("", hashed_password) is False


def test_hash_password_rejects_empty_password() -> None:
    try:
        hash_password("")
    except ValueError as error:
        assert str(error) == "Password must not be empty."
    else:
        raise AssertionError("Expected ValueError for an empty password.")
