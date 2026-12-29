"""Tests against the real PostgreSQL test database created by bootstrap.sql."""

from collections.abc import Iterator
from typing import Any

import psycopg
import pytest

from tests.helpers import TEST_DATABASE_URL

pytestmark = pytest.mark.db


@pytest.fixture(scope="module")
def connection() -> Iterator[psycopg.Connection[Any]]:
    with psycopg.connect(TEST_DATABASE_URL, connect_timeout=5, autocommit=True) as conn:
        yield conn


def test_creates_the_three_supabase_roles_with_the_right_flags(
    connection: psycopg.Connection[Any],
) -> None:
    rows = connection.execute(
        """
        select rolname, rolcanlogin, rolbypassrls
        from pg_roles
        where rolname in ('anon', 'authenticated', 'service_role')
        order by rolname
        """
    ).fetchall()

    assert rows == [
        ("anon", False, False),
        ("authenticated", False, False),
        ("service_role", False, True),
    ]


def test_creates_the_auth_storage_extensions_and_migration_schemas(
    connection: psycopg.Connection[Any],
) -> None:
    rows = connection.execute(
        """
        select schema_name
        from information_schema.schemata
        where schema_name in ('auth', 'storage', 'extensions', 'supabase_migrations', 'public')
        order by schema_name
        """
    ).fetchall()

    assert [row[0] for row in rows] == [
        "auth",
        "extensions",
        "public",
        "storage",
        "supabase_migrations",
    ]


def test_enables_the_required_postgresql_extensions(
    connection: psycopg.Connection[Any],
) -> None:
    rows = connection.execute(
        """
        select extname
        from pg_extension
        where extname in ('pgcrypto', 'btree_gist', 'pg_trgm')
        order by extname
        """
    ).fetchall()

    assert [row[0] for row in rows] == ["btree_gist", "pg_trgm", "pgcrypto"]


def test_implements_auth_uid_and_allows_anon_to_execute_it(
    connection: psycopg.Connection[Any],
) -> None:
    user_id = "22222222-2222-4222-8222-222222222222"

    with connection.transaction():
        connection.execute("set local role anon")
        connection.execute("select set_config('request.jwt.claim.sub', %s, true)", (user_id,))
        row = connection.execute("select auth.uid()::text as uid").fetchone()

    assert row is not None
    assert row[0] == user_id


def test_returns_null_from_auth_uid_when_no_user_is_set(
    connection: psycopg.Connection[Any],
) -> None:
    row = connection.execute("select auth.uid()::text as uid").fetchone()

    assert row is not None
    assert row[0] is None


def test_provides_storage_helper_functions_with_supabase_behaviour(
    connection: psycopg.Connection[Any],
) -> None:
    row = connection.execute(
        """
        select
            storage.foldername('business-1/service/photo.JPG') as folders,
            storage.filename('business-1/service/photo.JPG') as filename,
            storage.extension('business-1/service/photo.JPG') as extension
        """
    ).fetchone()

    assert row is not None
    assert tuple(row) == (["business-1", "service"], "photo.JPG", "jpg")


def test_has_the_migration_tracking_table(connection: psycopg.Connection[Any]) -> None:
    tables = connection.execute(
        """
        select table_name
        from information_schema.tables
        where table_schema = 'supabase_migrations' and table_name = 'schema_migrations'
        """
    ).fetchall()
    count_row = connection.execute(
        "select count(*) from supabase_migrations.schema_migrations"
    ).fetchone()

    assert tables == [("schema_migrations",)]
    assert count_row is not None
    assert count_row[0] >= 0
