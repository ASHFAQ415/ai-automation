"""Test isolation for the whole suite.

Each pytest session uses its own temporary SQLite file, so tests never read or
write backend/ai_automation.db. The environment is set before any app module is
imported. The session fails loudly if the app's engine is not on the temp file.
"""
from __future__ import annotations

import atexit
import os
import shutil
import tempfile
from pathlib import Path

import pytest

_TMP_DIR = Path(tempfile.mkdtemp(prefix="falu-tests-"))
_TMP_DB = _TMP_DIR / "test.db"
os.environ["TEST_MODE"] = "true"
os.environ["DATABASE_PATH"] = str(_TMP_DB)
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TMP_DB.as_posix()}"
atexit.register(shutil.rmtree, _TMP_DIR, ignore_errors=True)


@pytest.fixture(scope="session", autouse=True)
def _verify_isolated_database():
    from app import database
    from app.config import settings

    engine = getattr(database, "engine", None)
    if engine is None:
        raise RuntimeError(
            "conftest: app.database has no 'engine' attribute. "
            "Update _verify_isolated_database to match database.py."
        )
    url = str(engine.url).replace("\\", "/")
    if _TMP_DIR.as_posix() not in url:
        raise RuntimeError("conftest: the app engine is NOT on the temporary database. Refusing to run.")
    configured = getattr(settings, "DATABASE_PATH", None)
    if configured is not None and Path(str(configured)).resolve() != _TMP_DB.resolve():
        raise RuntimeError("conftest: settings.DATABASE_PATH is not the temporary database. Refusing to run.")
    import asyncio
    asyncio.run(database.init_db())
    yield
