from sqlalchemy.orm import Session

from db import SessionLocal
from models import User
from security import PASSWORD_HASH_PREFIXES, hash_password


def migrate_passwords(db: Session) -> int:
    migrated = 0
    for user in db.query(User).all():
        if user.password is not None and not user.password.startswith(PASSWORD_HASH_PREFIXES):
            user.password = hash_password(user.password)
            migrated += 1

    if migrated:
        db.commit()
    return migrated


if __name__ == "__main__":
    with SessionLocal() as db:
        migrated = migrate_passwords(db)
    print(f"Migrated {migrated} legacy password(s).")
