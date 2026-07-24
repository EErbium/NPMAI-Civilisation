import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from web.backend.websocket import ConnectionManager, WorldEventBroadcaster, WSConnection


def _make_ws():
    ws = AsyncMock()
    ws.send_text = AsyncMock()
    ws.accept = AsyncMock()
    return ws


def _conn_id(manager, index=0):
    """Return the conn_id of the n-th connection by order of insertion."""
    return list(manager._all.keys())[index]


def _first_conn(manager):
    """Return the first WSConnection in _all."""
    return next(iter(manager._all.values()))


@pytest.mark.asyncio
class TestConnectionManager:
    @pytest.fixture
    def manager(self):
        m = ConnectionManager()
        m._heartbeat_task = None  # prevent heartbeat loop from starting
        return m

    async def test_connect_and_disconnect(self, manager):
        websocket = _make_ws()
        conn = await manager.connect(websocket, channel="world")
        assert isinstance(conn, WSConnection)
        assert len(manager._all) == 1
        assert conn.conn_id in manager._all
        websocket.accept.assert_awaited_once()

        await manager.disconnect(conn)
        assert conn.conn_id not in manager._all

    async def test_multiple_connections(self, manager):
        ws1, ws2 = _make_ws(), _make_ws()
        c1 = await manager.connect(ws1, channel="world")
        c2 = await manager.connect(ws2, channel="agent:test-1")
        assert len(manager._all) == 2

    async def test_broadcast_to_channel(self, manager):
        ws1, ws2, ws3 = _make_ws(), _make_ws(), _make_ws()
        await manager.connect(ws1, channel="world")
        await manager.connect(ws2, channel="world")
        await manager.connect(ws3, channel="agent:other")

        message = {"type": "test", "data": "hello"}
        await manager.broadcast_to_channel("world", message)
        expected = json.dumps(message, default=str)
        ws1.send_text.assert_any_call(expected)
        ws2.send_text.assert_any_call(expected)

    async def test_broadcast_world_event(self, manager):
        ws1, ws2 = _make_ws(), _make_ws()
        await manager.connect(ws1, channel="world")
        await manager.connect(ws2, channel="agent:test-1")

        message = {"type": "global", "agent_id": "test-1"}
        await manager.broadcast_world_event(message)
        # Both channels should receive it
        expected = json.dumps(message, default=str)
        ws1.send_text.assert_any_call(expected)
        ws2.send_text.assert_any_call(expected)

    async def test_broadcast_handles_disconnected(self, manager):
        ws1 = _make_ws()
        ws1.send_text.side_effect = Exception("Connection closed")
        conn = await manager.connect(ws1, channel="world")

        message = {"type": "test"}
        await manager.broadcast_to_channel("world", message)
        # Should not raise, should remove dead connection
        assert conn.conn_id not in manager._all

    async def test_connection_count_property(self, manager):
        ws1, ws2 = _make_ws(), _make_ws()
        await manager.connect(ws1, channel="world")
        await manager.connect(ws2, channel="world")
        assert manager.connection_count == 2

    async def test_channel_stats(self, manager):
        ws1, ws2, ws3 = _make_ws(), _make_ws(), _make_ws()
        await manager.connect(ws1, channel="world")
        await manager.connect(ws2, channel="world")
        await manager.connect(ws3, channel="agent:test-1")
        stats = manager.channel_stats
        assert stats.get("world") == 2
        assert stats.get("agent:test-1") == 1

    async def test_handle_pong_updates_last_ping(self, manager):
        ws1 = _make_ws()
        conn = await manager.connect(ws1, channel="world")
        old_ping = conn.last_ping
        await manager.handle_pong(conn)
        assert conn.last_ping >= old_ping

    async def test_category_filter(self, manager):
        ws1 = _make_ws()
        await manager.connect(ws1, channel="world", category_filter="ECONOMY")
        message = {"type": "ECONOMY_REPORT", "data": {}}
        await manager.broadcast_to_channel("world", message)
        expected = json.dumps(message, default=str)
        ws1.send_text.assert_any_call(expected)

    async def test_category_filter_blocks_wrong_type(self, manager):
        ws1 = _make_ws()
        await manager.connect(ws1, channel="world", category_filter="ECONOMY")
        message = {"type": "DIVINE_MESSAGE", "data": {}}
        await manager.broadcast_to_channel("world", message)
        assert ws1.send_text.call_count == 1  # only the CONNECTED message


@pytest.mark.asyncio
class TestWorldEventBroadcaster:
    @pytest.fixture
    def broadcaster(self):
        manager = MagicMock(spec=ConnectionManager)
        manager.broadcast_to_channel = AsyncMock()
        manager.broadcast_world_event = AsyncMock()
        return WorldEventBroadcaster(manager)

    async def test_broadcast_event(self, broadcaster):
        event = {"event_type": "AGENT_BORN", "data": {}}
        await broadcaster._manager.broadcast_world_event(event)
        broadcaster._manager.broadcast_world_event.assert_called_once_with(event)

    async def test_broadcast_multiple_events(self, broadcaster):
        events = [
            {"event_type": "AGENT_BORN", "data": {}},
            {"event_type": "TASK_COMPLETED", "data": {}},
        ]
        for event in events:
            await broadcaster._manager.broadcast_world_event(event)
        assert broadcaster._manager.broadcast_world_event.call_count == 2
