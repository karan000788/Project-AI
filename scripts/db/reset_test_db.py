"""Recreates the local test database from empty.

Steps:
  1. find PostgreSQL (TEST_DATABASE_URL, local instance or Docker),
  2. drop and create the test database,
  3. apply scripts/db/bootstrap.sql,
  4. apply every supabase/migrations/*.sql in filename order.

Usage:
  python scripts/db/reset_test_db.py

This script never touches DATABASE_URL. Only the test database is reset.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote, unquote, urlsplit, urlunsplit

import psycopg

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TEST_PASSWORD = os.environ.get("TEST_DB_PASSWORD", "bookanything_test")
DEFAULT_TEST_PORT = int(os.environ.get("TEST_DB_PORT", "54329"))
DEFAULT_TEST_DATABASE = os.environ.get("TEST_DB_NAME", "bookanything_test")
DOCKER_CONTAINER = os.environ.get("TEST_DB_CONTAINER", "bookanything-test-db")
DATABASE_NAME_PATTERN = re.compile(r"^[a-z_][a-z0-9_]*$")
MIGRATION_PATTERN = re.compile(r"^(\d+)[_-](.+)\.sql$")


@dataclass
class TargetDatabase:
    """Connection URLs and source of the test database to reset."""

    admin_url: str
    database_name: str
    target_url: str
    source: Literal["env", "local", "docker"]


def replace_database_name(url: str, database_name: str) -> str:
    """Returns a copy of the URL that points at another database on the same server."""
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, f"/{database_name}", parts.query, ""))


def validate_database_name(name: str) -> str:
    """Allows lowercase letters, digits and underscores only."""
    if not DATABASE_NAME_PATTERN.fullmatch(name):
        raise ValueError(
            f'Invalid test database name "{name}". '
            "Use lowercase letters, digits and underscores only."
        )
    return name


def database_name_from_url(url: str) -> str:
    """Extracts and validates the database name from a PostgreSQL URL."""
    return validate_database_name(unquote(urlsplit(url).path.lstrip("/")))


def can_connect(url: str) -> bool:
    """Returns True when PostgreSQL answers a simple query within the timeout."""
    try:
        with psycopg.connect(url, connect_timeout=2) as connection:
            connection.execute("select 1")
        return True
    except Exception:
        return False


def local_admin_url() -> str:
    """Builds the admin URL for the local/Docker test server."""
    password = quote(DEFAULT_TEST_PASSWORD, safe="")
    return f"postgresql://postgres:{password}@127.0.0.1:{DEFAULT_TEST_PORT}/postgres"


def docker_available() -> bool:
    """Returns True when the Docker CLI can reach a running daemon."""
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return False
    return result.returncode == 0


def start_docker_database(admin_url: str) -> None:
    """Starts an existing test container or creates a new PostgreSQL 15 one."""
    existing = subprocess.run(
        ["docker", "inspect", DOCKER_CONTAINER],
        capture_output=True,
        text=True,
        check=False,
    )
    if existing.returncode == 0:
        start = subprocess.run(
            ["docker", "start", DOCKER_CONTAINER],
            capture_output=True,
            text=True,
            check=False,
        )
        if start.returncode != 0:
            raise RuntimeError(f"Could not start the test container: {start.stderr.strip()}")
    else:
        run = subprocess.run(
            [
                "docker",
                "run",
                "-d",
                "--name",
                DOCKER_CONTAINER,
                "-e",
                f"POSTGRES_PASSWORD={DEFAULT_TEST_PASSWORD}",
                "-p",
                f"{DEFAULT_TEST_PORT}:5432",
                "postgres:15-alpine",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if run.returncode != 0:
            raise RuntimeError(
                f"Could not start the test PostgreSQL container: {run.stderr.strip()}"
            )

    for _ in range(30):
        if can_connect(admin_url):
            return
        time.sleep(1)
    raise RuntimeError(
        f"The Docker test database did not become ready. Check `docker logs {DOCKER_CONTAINER}`."
    )


def resolve_target() -> TargetDatabase:
    """Finds the test database in this order: env, local PostgreSQL, Docker."""
    explicit_url = os.environ.get("TEST_DATABASE_URL")
    if explicit_url:
        database_name = database_name_from_url(explicit_url)
        return TargetDatabase(
            admin_url=replace_database_name(explicit_url, "postgres"),
            database_name=database_name,
            target_url=explicit_url,
            source="env",
        )

    admin_url = local_admin_url()
    if can_connect(admin_url):
        database_name = validate_database_name(DEFAULT_TEST_DATABASE)
        return TargetDatabase(
            admin_url=admin_url,
            database_name=database_name,
            target_url=replace_database_name(admin_url, database_name),
            source="local",
        )

    if not docker_available():
        raise RuntimeError(
            "\n".join(
                [
                    "No test PostgreSQL is available.",
                    f"Tried 127.0.0.1:{DEFAULT_TEST_PORT} and Docker, but neither worked.",
                    "Options:",
                    "  1. Start Docker Desktop, then run `python scripts/db/reset_test_db.py` again.",
                    "  2. Run a PostgreSQL 15+ server and set TEST_DATABASE_URL.",
                    "  3. Install PostgreSQL locally on port 54329 with password bookanything_test.",
                ]
            )
        )

    start_docker_database(admin_url)
    database_name = validate_database_name(DEFAULT_TEST_DATABASE)
    return TargetDatabase(
        admin_url=admin_url,
        database_name=database_name,
        target_url=replace_database_name(admin_url, database_name),
        source="docker",
    )


def quote_identifier(name: str) -> str:
    """Quotes a validated SQL identifier."""
    return f'"{name}"'


def migration_files() -> list[Path]:
    """Returns supabase/migrations/*.sql in filename order."""
    directory = ROOT / "supabase" / "migrations"
    if not directory.is_dir():
        return []
    return sorted(path for path in directory.iterdir() if path.suffix == ".sql" and path.is_file())


def apply_migration(connection: psycopg.Connection[Any], path: Path) -> None:
    """Applies one migration and records it in the same transaction."""
    match = MIGRATION_PATTERN.fullmatch(path.name)
    if not match:
        raise ValueError(
            f'Migration "{path.name}" must be named like 0001_create_core.sql '
            "(number, underscore, name)."
        )
    version, name = match.group(1), match.group(2)
    sql_text = path.read_text(encoding="utf-8")

    with connection.transaction():
        connection.execute(sql_text)
        connection.execute(
            "insert into supabase_migrations.schema_migrations (version, name) values (%s, %s)",
            (version, name),
        )


def reset_database(target: TargetDatabase) -> None:
    """Drops and recreates the target database, then applies SQL files."""
    admin = psycopg.connect(target.admin_url, connect_timeout=5, autocommit=True)
    try:
        admin.execute(
            f"drop database if exists {quote_identifier(target.database_name)} with (force)"
        )
        admin.execute(f"create database {quote_identifier(target.database_name)}")
    finally:
        admin.close()

    bootstrap_sql = (ROOT / "scripts" / "db" / "bootstrap.sql").read_text(encoding="utf-8")
    with psycopg.connect(target.target_url, connect_timeout=5, autocommit=True) as connection:
        connection.execute(bootstrap_sql)
        connection.execute("set search_path to public, extensions, auth, storage")

        files = migration_files()
        for file in files:
            apply_migration(connection, file)
            print(f"  applied migration {file.name}")

    print("Test database reset complete.")
    print(f"  source:    {target.source}")
    print(f"  database:  {target.database_name}")
    print(f"  migrations applied: {len(files)}")


def main() -> int:
    try:
        target = resolve_target()
        reset_database(target)
    except Exception as error:
        print(f"Test database reset failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
