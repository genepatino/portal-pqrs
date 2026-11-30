"""Check that the root .env and backend/.env hold the same credentials, without printing them.

Usage, from backend/ with the virtualenv active:
    python -m scripts.check_env
"""

from pathlib import Path
from urllib.parse import urlparse

from dotenv import dotenv_values

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent

root_env = dotenv_values(ROOT_DIR / ".env")
url = urlparse(dotenv_values(BACKEND_DIR / ".env").get("DATABASE_URL") or "")
password = root_env.get("POSTGRES_PASSWORD") or ""

checks = {
    "same user in both .env files": root_env.get("POSTGRES_USER") == url.username,
    "same password in both .env files": password == url.password,
    "same database in both .env files": root_env.get("POSTGRES_DB") == url.path.lstrip("/"),
    "password has only letters and digits": password.isalnum(),
    "password differs from the example one": password != "fakepassword",
}

for description, ok in checks.items():
    print(f"{'OK  ' if ok else 'FAIL'} {description}")
