from pathlib import Path
from sqlalchemy import create_engine

BASE_DIR = Path("c:/Users/YAMINI/Desktop/CA_Assistant/ca-notice/backend")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{BASE_DIR / 'ca_assistant.db'}"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
try:
    with engine.connect() as conn:
        print("Connected:", conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall())
except Exception as e:
    print("Error:", e)
