import hmac

from werkzeug.security import check_password_hash, generate_password_hash


PASSWORD_HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(
    stored_password: str | None,
    submitted_password: str | None,
) -> tuple[bool, str | None]:
    if not isinstance(stored_password, str) or not isinstance(submitted_password, str):
        return False, None
    if not submitted_password:
        return False, None

    if stored_password.startswith(PASSWORD_HASH_PREFIXES):
        try:
            return check_password_hash(stored_password, submitted_password), None
        except ValueError:
            return False, None

    if hmac.compare_digest(stored_password, submitted_password):
        return True, hash_password(submitted_password)
    return False, None
