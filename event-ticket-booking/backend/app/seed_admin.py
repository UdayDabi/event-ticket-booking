"""Create an admin user: python -m app.seed_admin admin@example.com StrongPass123"""
import sys

from app.database import Base, SessionLocal, engine
from app.models import User
from app.security import hash_password


def main(email: str, password: str) -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.query(User).filter(User.email == email.lower()).first():
            print("User already exists")
            return
        db.add(User(name="Admin", email=email.lower(),
                    password_hash=hash_password(password), role="admin"))
        db.commit()
        print(f"Admin {email} created")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])