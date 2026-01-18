"""
Load CSV files into SQL Server database.
Input: Various CSV files (event_meta.csv, placingsData.csv, etc.)
Output: SQL Server tables

Usage:
    python app_dropFillSQL.py

Configuration:
    Requires config.ini with database credentials:
    [output_db]
    server = your_server
    database = your_database
    user = your_user
    pwd = your_password
    driver = ODBC+Driver+17+for+SQL+Server
"""

import configparser
import pandas as pd
import os

try:
    import pyodbc
    import sqlalchemy
    from sqlalchemy import create_engine
    HAS_SQL = True
except ImportError:
    HAS_SQL = False
    print("Warning: pyodbc/sqlalchemy not installed. SQL export disabled.")
    print("Install with: pip install pyodbc sqlalchemy")


# ============ CONFIGURATION ============
# List of CSV files to load (without .csv extension)
FILES_TO_TABLES = [
    # 'listParse_factions',
    # 'listParse_units',
    # 'event_army_lists_events',
    # 'pairingsData',
    # 'placingsData',
    # 'events_links',
    'event_meta',
]
# =======================================


def main():
    if not HAS_SQL:
        print("SQL libraries not available. Exiting.")
        return

    # Load config
    config = configparser.ConfigParser()
    config_path = 'config.ini'

    if not os.path.exists(config_path):
        print(f"Error: {config_path} not found.")
        print("Create config.ini with the following format:")
        print("""
[output_db]
server = your_server
database = your_database
user = your_user
pwd = your_password
driver = ODBC+Driver+17+for+SQL+Server
        """)
        return

    config.read(config_path)

    try:
        c = config['output_db']
        conn_string = f"mssql+pyodbc://{c['user']}:{c['pwd']}@{c['server']}/{c['database']}?driver={c['driver']}&trusted_connection=Yes"
        engine = sqlalchemy.create_engine(conn_string, echo=False)
        engine.connect()
        print("Connected to database successfully")
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return

    cwd = os.getcwd()

    for f in FILES_TO_TABLES:
        csv_path = f"{f}.csv"

        if not os.path.exists(csv_path):
            print(f"Warning: {csv_path} not found, skipping")
            continue

        try:
            df = pd.read_csv(csv_path, low_memory=False)
            print(f"\n{f}:")
            print(f"  Original shape: {df.shape}")

            # Drop columns with very few values (< 1% of rows)
            threshold = int(0.01 * df.shape[0])
            df.dropna(axis=1, thresh=threshold, inplace=True)
            print(f"  After dropping sparse columns: {df.shape}")

            # Write to SQL
            df.to_sql(f, engine, if_exists='replace', index=False)
            print(f"  Written to SQL table: {f}")

        except Exception as e:
            print(f"Error processing {f}: {e}")
            continue

    print("\nDone!")


if __name__ == "__main__":
    main()
