"""Unit tests for Agent session deletion.

These tests cover the sync/async dispatch of ``Agent.delete_session`` and
``Agent.adelete_session``, ensuring the synchronous path refuses an async
database instead of silently leaving the deletion coroutine un-awaited.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from agno.agent.agent import Agent
from agno.db.base import AsyncBaseDb, BaseDb


def _create_sync_db():
    """Create a concrete ``BaseDb`` instance with abstract methods stubbed."""
    abstract_methods = {
        name: MagicMock() for name in dir(BaseDb) if getattr(getattr(BaseDb, name, None), "__isabstractmethod__", False)
    }
    db = type("MockSyncDb", (BaseDb,), abstract_methods)()
    db.delete_session = MagicMock(return_value=True)
    return db


def _create_async_db():
    """Create a concrete ``AsyncBaseDb`` instance with abstract methods stubbed."""
    abstract_methods = {
        name: AsyncMock()
        for name in dir(AsyncBaseDb)
        if getattr(getattr(AsyncBaseDb, name, None), "__isabstractmethod__", False)
    }
    db = type("MockAsyncDb", (AsyncBaseDb,), abstract_methods)()
    db.delete_session = AsyncMock(return_value=True)
    return db


def test_delete_session_with_sync_db_calls_db():
    """The sync path forwards to the database when a sync db is configured."""
    db = _create_sync_db()
    agent = Agent(db=db)

    agent.delete_session(session_id="s1", user_id="u1")

    db.delete_session.assert_called_once_with(session_id="s1", user_id="u1")


def test_delete_session_with_async_db_raises():
    """The sync path must refuse an async db rather than drop the coroutine."""
    db = _create_async_db()
    agent = Agent(db=db)

    with pytest.raises(ValueError, match="adelete_session"):
        agent.delete_session(session_id="s1", user_id="u1")

    db.delete_session.assert_not_called()


def test_delete_session_without_db_is_noop():
    """Deleting with no db configured is a safe no-op."""
    agent = Agent()
    # Should not raise.
    agent.delete_session(session_id="s1", user_id="u1")


@pytest.mark.asyncio
async def test_adelete_session_with_async_db_awaits():
    """The async path awaits the coroutine on an async db."""
    db = _create_async_db()
    agent = Agent(db=db)

    await agent.adelete_session(session_id="s1", user_id="u1")

    db.delete_session.assert_awaited_once_with(session_id="s1", user_id="u1")
