"""Database helpers. Phase 0 only needs a safe readiness check."""

import asyncio
import time
from dataclasses import dataclass

import psycopg


@dataclass(frozen=True)
class DatabaseCheck:
    """Result of a readiness database check."""

    ok: bool
    latency_ms: int


def _check_database_sync(database_url: str) -> DatabaseCheck:
    """Runs one short-lived connection check and never raises."""
    started_at = time.perf_counter()
    try:
        with psycopg.connect(database_url, connect_timeout=2) as connection:
            connection.execute("select 1")
        latency_ms = round((time.perf_counter() - started_at) * 1000)
        return DatabaseCheck(ok=True, latency_ms=latency_ms)
    except Exception:
        # Driver messages can contain connection strings or SQL, so they are
        # deliberately swallowed and the caller only sees ok=False.
        latency_ms = round((time.perf_counter() - started_at) * 1000)
        return DatabaseCheck(ok=False, latency_ms=latency_ms)


async def check_database(database_url: str | None) -> DatabaseCheck:
    """Checks PostgreSQL without blocking the event loop.

    psycopg's async mode does not support the default Proactor event loop on
    Windows, so the sync driver runs in a worker thread. That works on every
    platform. A connection pool arrives with the Phase 1 data layer.
    """
    if not database_url:
        return DatabaseCheck(ok=False, latency_ms=0)
    return await asyncio.to_thread(_check_database_sync, database_url)
