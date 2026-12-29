"""Shared helpers for tests."""

import os
import re

# Disposable database created by scripts/db/reset_test_db.py.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://postgres:bookanything_test@127.0.0.1:54329/bookanything_test",
)

UUID_PATTERN = re.compile(r"^[0-9a-f-]{36}$")
