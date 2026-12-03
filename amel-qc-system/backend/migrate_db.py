import os
import sys
import sqlite3
import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Ensure backend path is in sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.config import settings
from core.database import Base, InspectionLog, DatasetItem, User

def main():
    print("====================================================")
    print("Database Initializer & SQLite to MySQL Migrator")
    print("====================================================")
    
    # 1. Parse connection settings
    db_url = settings.database_url
    print(f"Target Database URL: {db_url}")
    
    if not db_url.startswith("mysql"):
        print("Error: Target database is not MySQL. Please update .env DATABASE_URL to a mysql connection string.")
        return

    # 2. Extract server URL (without db name) to create database if not exists
    # e.g., mysql+pymysql://root:@localhost:3306/amel_qc -> mysql+pymysql://root:@localhost:3306/
    base_url, db_name = db_url.rsplit('/', 1)
    
    print(f"Connecting to MySQL server at {base_url}...")
    try:
        # Create database first (connecting to server root level)
        temp_engine = create_engine(base_url)
        with temp_engine.connect() as conn:
            # We use commit-as-we-go behavior for DDL
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{db_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"))
            conn.commit()
        print(f"Database `{db_name}` is ready (created or already exists).")
    except Exception as e:
        print(f"\n❌ Connection failed! Please make sure your MySQL server (phpMyAdmin/XAMPP) is running.")
        print(f"Detail error: {e}")
        return

    # 3. Create tables in MySQL using SQLAlchemy
    print("\nCreating tables in MySQL...")
    mysql_engine = create_engine(db_url)
    try:
        Base.metadata.create_all(bind=mysql_engine)
        print("Tables created successfully.")
    except Exception as e:
        print(f"❌ Failed to create tables: {e}")
        return

    # 4. Migrate data from SQLite to MySQL
    sqlite_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amel_qc.db")
    if not os.path.exists(sqlite_path):
        print(f"\nSQLite database file not found at {sqlite_path}. Skipping data migration.")
        print("All tables have been initialized in MySQL.")
        return

    print(f"\nMigrating data from SQLite ({sqlite_path}) to MySQL...")
    try:
        # Connect to SQLite
        sqlite_conn = sqlite3.connect(sqlite_path)
        sqlite_cursor = sqlite_conn.cursor()

        # Connect to MySQL Session
        SessionLocal = sessionmaker(bind=mysql_engine)
        mysql_db = SessionLocal()

        # Migrate inspection_logs
        sqlite_cursor.execute("SELECT id, image_filename, prediction, confidence, features, created_at, operator_name FROM inspection_logs")
        logs = sqlite_cursor.fetchall()
        
        # Check if logs already exist in MySQL to avoid duplicates
        existing_log_ids = {row[0] for row in mysql_db.query(InspectionLog.id).all()}
        
        migrated_logs = 0
        for log in logs:
            log_id = log[0]
            if log_id in existing_log_ids:
                continue
            
            # Convert created_at string to datetime if necessary
            created_at_val = log[5]
            if isinstance(created_at_val, str):
                try:
                    # Remove potential space/timezone anomalies
                    if " " in created_at_val:
                        created_at_val = datetime.datetime.fromisoformat(created_at_val.replace(" ", "T"))
                    else:
                        created_at_val = datetime.datetime.fromisoformat(created_at_val)
                except ValueError:
                    created_at_val = datetime.datetime.utcnow()

            mysql_log = InspectionLog(
                id=log[0],
                image_filename=log[1],
                prediction=log[2],
                confidence=log[3],
                features=log[4],
                created_at=created_at_val,
                operator_name=log[6]
            )
            mysql_db.add(mysql_log)
            migrated_logs += 1

        # Migrate dataset_items
        sqlite_cursor.execute("SELECT id, filename, label, filepath, added_at, notes FROM dataset_items")
        items = sqlite_cursor.fetchall()
        
        # Check if items already exist in MySQL
        existing_item_ids = {row[0] for row in mysql_db.query(DatasetItem.id).all()}
        
        migrated_items = 0
        for item in items:
            item_id = item[0]
            if item_id in existing_item_ids:
                continue

            added_at_val = item[4]
            if isinstance(added_at_val, str):
                try:
                    if " " in added_at_val:
                        added_at_val = datetime.datetime.fromisoformat(added_at_val.replace(" ", "T"))
                    else:
                        added_at_val = datetime.datetime.fromisoformat(added_at_val)
                except ValueError:
                    added_at_val = datetime.datetime.utcnow()

            mysql_item = DatasetItem(
                id=item[0],
                filename=item[1],
                label=item[2],
                filepath=item[3],
                added_at=added_at_val,
                notes=item[5]
            )
            mysql_db.add(mysql_item)
            migrated_items += 1

        # Migrate users
        sqlite_cursor.execute("SELECT id, username, password_hash, full_name, role, created_at FROM users")
        user_rows = sqlite_cursor.fetchall()
        existing_user_ids = {row[0] for row in mysql_db.query(User.id).all()}
        migrated_users = 0
        for u in user_rows:
            if u[0] in existing_user_ids:
                continue
            created_at_val = u[5]
            if isinstance(created_at_val, str):
                try:
                    if " " in created_at_val:
                        created_at_val = datetime.datetime.fromisoformat(created_at_val.replace(" ", "T"))
                    else:
                        created_at_val = datetime.datetime.fromisoformat(created_at_val)
                except ValueError:
                    created_at_val = datetime.datetime.utcnow()
            mysql_user = User(
                id=u[0],
                username=u[1],
                password_hash=u[2],
                full_name=u[3],
                role=u[4],
                created_at=created_at_val
            )
            mysql_db.add(mysql_user)
            migrated_users += 1

        mysql_db.commit()
        mysql_db.close()
        sqlite_conn.close()

        print(f"\nMigration completed successfully:")
        print(f"- Migrated {migrated_logs} logs to `inspection_logs` table.")
        print(f"- Migrated {migrated_items} items to `dataset_items` table.")
        print(f"- Migrated {migrated_users} users to `users` table.")
        print("\n*** Database is fully ready to be used with MySQL/phpMyAdmin! ***")

    except Exception as e:
        print(f"\n[ERROR] Error during migration: {e}")

if __name__ == "__main__":
    main()
