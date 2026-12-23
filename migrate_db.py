
import sqlite3

conn = sqlite3.connect("creditlift.db")

tables = ["credit_records", "payments"]

for table in tables:
    columns = conn.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    column_names = [column[1] for column in columns]

    if "user_id" not in column_names:
        conn.execute(
            f"ALTER TABLE {table} ADD COLUMN user_id INTEGER"
        )
        print(f"user_id added to {table}")

conn.commit()
conn.close()

print("Database migration completed successfully!")
