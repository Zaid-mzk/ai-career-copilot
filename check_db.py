from sqlalchemy import text
from db import engine
from sqlalchemy import text
from db import Base, engine
from models import User, Reports

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT DATABASE(), 1"))
        database, value = result.fetchone()
        ssl_result = connection.execute(
            text("SHOW STATUS LIKE 'Ssl_version'")
        )

        tables = connection.execute(text("SHOW TABLES"))

        print("\nTables in test database:")
        for table in tables:
            print(table[0])
        print("TLS version:", ssl_result.fetchone()[1])

        print("Database connection successful!")
        print("Connected database:", database)
        print("Test result:", value)

except Exception as e:
    print("Database connection failed!")
    print(type(e).__name__, e)


Base.metadata.create_all(bind=engine)

print("Table creation command executed!")