
from database import get_connection

print("\nBRIEFREADY DATABASE CHECK")
print("=" * 50)

with get_connection() as connection:

    # 1. List all database tables
    tables = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
        """
    ).fetchall()

    print("\n1. DATABASE TABLES")
    for table in tables:
        print("-", table["name"])

    # 2. Check required clarification-related tables
    required_tables = [
        "clarifications",
        "clarification_history",
        "source_records",
        "requirement_source_links",
    ]

    existing_tables = [table["name"] for table in tables]

    print("\n2. REQUIRED TABLE CHECK")

    for table_name in required_tables:
        if table_name in existing_tables:
            print(f"[OK] {table_name}")
        else:
            print(f"[MISSING] {table_name}")

    # 3. Display columns in clarification-related tables
    print("\n3. TABLE STRUCTURE")

    for table_name in [
        "clarifications",
        "clarification_history",
        "source_records",
    ]:
        if table_name in existing_tables:
            columns = connection.execute(
                f"PRAGMA table_info({table_name})"
            ).fetchall()

            print(f"\n{table_name}:")
            for column in columns:
                print(
                    f"  {column['name']} "
                    f"({column['type']})"
                )

print("\nDATABASE CHECK COMPLETED")

