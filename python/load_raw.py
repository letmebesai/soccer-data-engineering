"""Load the seven European Soccer source tables into a dedicated MySQL schema."""
import argparse
import os
from pathlib import Path
import sqlite3
from contextlib import closing

import mysql.connector

TABLES = ("country", "league", "team", "player", "player_attributes",
          "team_attributes", "match")


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
        database="soccer_dw", charset="utf8mb4", autocommit=True,
        allow_local_infile=False,
    )


def identifier(name):
    return "`" + name.replace("`", "``") + "`"


def inspect_source(source):
    schemas = {}
    for table in TABLES:
        columns = source.execute(f"PRAGMA table_info({identifier(table)})").fetchall()
        if not columns or not source.execute(f"SELECT 1 FROM {identifier(table)} LIMIT 1").fetchone():
            raise ValueError(f"Missing or empty source table: {table}")
        schemas[table] = columns
    return schemas


def load(source, cursor, replace):
    schemas = inspect_source(source)
    cursor.execute("SHOW TABLES")
    existing = {row[0].lower() for row in cursor.fetchall()}
    if existing.intersection(TABLES) and not replace:
        raise SystemExit("Raw tables exist. Use --replace-raw only for a full refresh.")
    for table, columns in schemas.items():
        target = identifier(table)
        fields = []
        for _, name, kind, *_ in columns:
            sql_type = {"INTEGER": "BIGINT", "NUMERIC": "DOUBLE", "REAL": "DOUBLE"}.get(
                kind.upper(), "LONGTEXT")
            fields.append(f"{identifier(name)} {sql_type}")
        if replace:
            cursor.execute(f"DROP TABLE IF EXISTS {target}")
        cursor.execute(f"CREATE TABLE {target} ({', '.join(fields)}) ENGINE=InnoDB")
        placeholders = ", ".join(["%s"] * len(columns))
        rows = source.execute(f"SELECT * FROM {target}")
        count = 0
        while batch := rows.fetchmany(50 if table == "match" else 1000):
            cursor.executemany(f"INSERT INTO {target} VALUES ({placeholders})", batch)
            count += len(batch)
        cursor.execute(f"SELECT COUNT(*) FROM {target}")
        if cursor.fetchone()[0] != count:
            raise RuntimeError(f"Raw count mismatch for {table}")
        print(f"{table}: {count:,} rows verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--replace-raw", action="store_true", help="Drop and reload raw tables")
    args = parser.parse_args()
    uri = args.source.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as source, connect() as db, db.cursor() as cursor:
        load(source, cursor, args.replace_raw)
