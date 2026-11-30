"""Promote an existing user to officer.

Usage, from backend/ with the virtualenv active and the database running:
    python -m scripts.create_officer user@example.com
"""

import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Role, User

if len(sys.argv) != 2:
    print("Usage: python -m scripts.create_officer <email>")
    sys.exit(1)

email = sys.argv[1].lower()

with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == email))

    if user is None:
        print(f"No user found with email {email}")
        sys.exit(1)

    if user.role == Role.officer:
        print(f"{user.name} ({email}) is already an officer")
        sys.exit(0)

    user.role = Role.officer
    db.commit()
    print(f"{user.name} ({email}) is now an officer")
