"""Connect to PostgreSQL with the engine from app/database.py and show where it connected.

Usage, from backend/ with the virtualenv active and the database running:
    python -m scripts.check_connection
"""

from sqlalchemy import text

from app.database import engine

with engine.connect() as conn:
    version = conn.execute(text("select version()")).scalar()
    user = conn.execute(text("select current_user")).scalar()
    database = conn.execute(text("select current_database()")).scalar()

print(version)
print(f"user: {user} | database: {database}")
