
from contextlib import closing
from backend.database import get_db


def migrate_auth():
    with closing(get_db()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(users)")
            }

            new_columns = {
                "email": "TEXT",
                "password_hash": "TEXT",
                "dietary_preference": "TEXT DEFAULT 'Not specified'",
                "max_calories": "REAL",
                "min_protein": "REAL",
                "created_at": "TEXT"
            }

            for name, definition in new_columns.items():
                if name not in columns:
                    conn.execute(
                        f"ALTER TABLE users ADD COLUMN {name} {definition}"
                    )
                    print(f"Added column: {name}")

            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email
                ON users(email COLLATE NOCASE)
            """)

            integrity = conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            violations = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            if integrity != "ok" or violations:
                raise RuntimeError("Database validation failed")

    print("Authentication migration completed successfully.")
    print("Database integrity: OK")
    print("Foreign key violations: 0")


if __name__ == "__main__":
    migrate_auth()
