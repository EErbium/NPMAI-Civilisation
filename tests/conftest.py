"""Test configuration for NPMAI-Civilisation.

Module-level patches are applied at import time (before any test files are
collected) so that all transitive imports from the project's modules get
the mocked versions of Singletons like SupabaseClient and EventLogger.
"""

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest

# Ensure the project root is on sys.path for imports
PROJECT_ROOT = Path(__file__).resolve().parent.parent / "npmai_agentic_world"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ---------------------------------------------------------------------------
# MockSupabaseClient — simulates the real singleton without network I/O
# ---------------------------------------------------------------------------

class MockSupabaseClient:
    """In-process fake Supabase client. Stores rows in dicts, supports all
    methods the real client exposes."""

    _instance: Optional["MockSupabaseClient"] = None
    _instance_lock = asyncio.Lock()

    def __init__(self):
        self._tables: dict[str, list[dict[str, Any]]] = {}
        self._connected: bool = True
        self._url: str = ""
        self._key: str = ""

    @classmethod
    async def get_instance(cls) -> "MockSupabaseClient":
        async with cls._instance_lock:
            if cls._instance is None:
                cls._instance = cls.__new__(cls)
                cls._instance._tables = {}
                cls._instance._connected = True
                cls._instance._url = ""
                cls._instance._key = ""
            return cls._instance

    @classmethod
    def reset_singleton(cls) -> None:
        cls._instance = None

    @property
    def is_connected(self) -> bool:
        return self._connected

    @is_connected.setter
    def is_connected(self, value: bool) -> None:
        self._connected = value

    async def connect(self, max_retries: int = 1, base_delay: float = 0.01) -> None:
        self._connected = True

    async def health_check(self) -> bool:
        return self._connected

    def create_all_tables(self) -> None:
        pass

    async def insert(self, table: str, row: dict[str, Any]) -> list[dict[str, Any]]:
        return await self.batch_insert(table, [row])

    async def batch_insert(self, table: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not self._connected:
            from data.supabase_client import SupabaseConnectionError
            raise SupabaseConnectionError(f"Cannot insert into {table}: not connected")
        if table not in self._tables:
            self._tables[table] = []
        self._tables[table].extend(rows)
        return rows

    async def select(self, table: str, filters: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        """Alias for query() — matches the real client's select() API."""
        return await self.query(table, filters=filters)

    async def update(
        self, table: str, filters: Optional[dict[str, Any]] = None, data: Optional[dict[str, Any]] = None
    ) -> list[dict[str, Any]]:
        """In-place update of matching rows."""
        if filters and self._tables.get(table):
            for row in self._tables[table]:
                if all(row.get(k) == v for k, v in filters.items()):
                    if data:
                        row.update(data)
        return []

    async def execute_sql(self, sql: str) -> None:
        """No-op for tests."""

    async def query(
        self,
        table: str,
        filters: Optional[dict[str, Any]] = None,
        order_by: Optional[str] = None,
        descending: bool = True,
        limit: Optional[int] = None,
        count_only: bool = False,
    ) -> list[dict[str, Any]]:
        if not self._connected:
            from data.supabase_client import SupabaseConnectionError
            raise SupabaseConnectionError(f"Cannot query {table}: not connected")
        rows = list(self._tables.get(table, []))
        if filters:
            for key, value in filters.items():
                rows = [r for r in rows if r.get(key) == value]
        key_fn = None
        if order_by:
            def _key(r, _k=order_by):
                return r.get(_k, "")
            key_fn = _key
        if key_fn:
            rows = sorted(rows, key=key_fn, reverse=descending)
        if limit is not None:
            rows = rows[:limit]
        if count_only:
            return [{"count": len(rows)}]
        return rows

    async def truncate_table(self, table: str) -> None:
        self._tables[table] = []

    def rpc(self, name: str, params: dict[str, Any]) -> "MockRPCResponse":
        return MockRPCResponse([])

    def reset(self) -> None:
        self._tables.clear()
        self._connected = True


class MockRPCResponse:
    def __init__(self, data: list[Any]):
        self.data = data

    def execute(self) -> "MockRPCResponse":
        return self


# ---------------------------------------------------------------------------
# Module-level patches — applied once before any test is collected.
# These prevent the real SupabaseClient/EventLogger from being imported
# by any project module that's loaded during test collection.
# ---------------------------------------------------------------------------

# ── Helper: wrap a value so it returns directly on () and also on await ──
class _AwaitableProxy:
    """Delegates attribute access to *wrapped* but is also directly awaitable
    (returning *wrapped*). This lets callers use both
    ``client = get_instance()`` and ``client = await get_instance()``."""

    def __init__(self, wrapped):
        self._wrapped = wrapped

    def __getattr__(self, name):
        return getattr(self._wrapped, name)

    def __await__(self):
        async def _return_self():
            return self._wrapped
        return _return_self().__await__()


def _make_callable(value):
    """Return a callable that returns an `_AwaitableProxy` around *value*,
    and is itself also awaitable (returning the proxy → which returns *value*)."""
    proxy = _AwaitableProxy(value)

    async def _await_proxy():
        return proxy

    def _fn():
        return proxy

    _fn.__await__ = lambda: _await_proxy().__await__()
    return _fn


# Mock the real SupabaseClient class so modules that import it get the mock
_mock_supabase_instance = MockSupabaseClient()
_mock_supabase_patcher = patch("data.supabase_client.SupabaseClient")
_mock_supabase_patched_cls = _mock_supabase_patcher.start()
_mock_supabase_patched_cls.get_instance = _make_callable(_mock_supabase_instance)
_mock_supabase_patched_cls._instance = _mock_supabase_instance

# Mock the real EventLogger class so modules that import it get the mock
_mock_event_logger_instance = MagicMock()
_mock_event_logger_instance.log = AsyncMock()
_mock_event_logger_instance.flush = AsyncMock()
_mock_event_logger_instance.stop = AsyncMock()
_mock_event_logger_instance.log_agent_born = AsyncMock()
_mock_event_logger_instance.log_agent_died = AsyncMock()
_mock_event_logger_instance.log_task_completed = AsyncMock()
_mock_event_logger_instance.log_reproduction = AsyncMock()
_mock_event_logger_instance.log_migration = AsyncMock()
_mock_event_logger_instance.log_divine = AsyncMock()
_mock_event_logger_instance.log_bad_activity = AsyncMock()
_mock_event_logger_instance.get_agent_history = AsyncMock(return_value=[])
_mock_event_logger_instance.get_territory_events = AsyncMock(return_value=[])

_mock_event_logger_patcher = patch("data.event_logger.EventLogger")
_mock_event_logger_patched_cls = _mock_event_logger_patcher.start()
_mock_event_logger_patched_cls.get_instance = _make_callable(_mock_event_logger_instance)
_mock_event_logger_patched_cls.advance_tick = MagicMock()
_mock_event_logger_patched_cls._instance = _mock_event_logger_instance


# ---------------------------------------------------------------------------
# Public fixtures for tests to reference
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_supabase():
    """Provide the shared MockSupabaseClient instance (resets state per test)."""
    _mock_supabase_instance.reset()
    MockSupabaseClient.reset_singleton()
    yield _mock_supabase_instance


@pytest.fixture
def mock_event_logger():
    """Provide the shared mock EventLogger instance."""
    yield _mock_event_logger_instance


@pytest.fixture(autouse=True)
def _clean_settings():
    """Ensure clean settings for each test (no file-system side effects)."""
    from config.settings import ExperimentSettings
    with patch("config.settings.load_settings", return_value=ExperimentSettings()):
        yield


@pytest.fixture(autouse=True)
def _reset_rate_limiters():
    """Clear in-memory rate-limiter buckets between tests."""
    import web.backend.auth as _auth_mod
    _auth_mod._rate_limiter._buckets.clear()


@pytest.fixture(autouse=True)
def _no_sys_path_mutations():
    """Prevent sys.path injection side effects during test runs."""
    original_path = list(sys.path)
    yield
    sys.path[:] = original_path


@pytest.fixture
def temp_dir():
    """Provide a temporary directory for tests that write files."""
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def mock_agent():
    """Create a minimal mock agent dict/object for economy/governance tests."""
    return {
        "agent_id": "test-agent-001",
        "name": "TestAgent",
        "credits": 50.0,
        "status": "ACTIVE",
        "generation": 1,
        "reputation": 0.8,
        "territory_id": "test-territory-001",
        "memory": MagicMock(episodic=[]),
        "active_tools": [],
        "relationships": {},
        "divine_favor": 0.0,
        "age": 10,
        "health": 1.0,
        "max_age": 150_000,
    }
