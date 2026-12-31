"""Limit bursts of synchronous text updates in the ChatKit renderer (#92)."""

import asyncio
from collections.abc import AsyncGenerator, AsyncIterator

from chatkit.types import (
    AssistantMessageContentPartTextDelta,
    ThreadItemUpdatedEvent,
    ThreadStreamEvent,
)

MAX_BATCH_CHARS = 4096
BATCH_SECONDS = 1 / 30


async def _collect_text(
    events: AsyncIterator[ThreadStreamEvent],
    item_id: str,
    part: AssistantMessageContentPartTextDelta,
    deadline: float,
    flushed: asyncio.Event,
) -> ThreadStreamEvent | None:
    """Return the first unmerged event, or None if we hit a limit."""
    loop = asyncio.get_running_loop()
    # Keep one pending read across a pause. Ready deltas can share
    # this task until the batch fills or a different event arrives.
    collected = 0
    while len(part.delta) < MAX_BATCH_CHARS and loop.time() < deadline:
        if collected and collected % 128 == 0:
            # A buffered iterator may return synchronously for the whole burst.
            await asyncio.sleep(0)
            if flushed.is_set() or loop.time() >= deadline:
                break
        following = await anext(events)
        if (
            flushed.is_set()
            or loop.time() >= deadline
            or not isinstance(following, ThreadItemUpdatedEvent)
            or not isinstance(following.update, AssistantMessageContentPartTextDelta)
            or following.item_id != item_id
            or following.update.content_index != part.content_index
            or len(part.delta) + len(following.update.delta) > MAX_BATCH_CHARS
        ):
            return following
        part.delta += following.update.delta
        collected += 1
    return None


async def batch_text_deltas(
    events: AsyncIterator[ThreadStreamEvent],
) -> AsyncGenerator[ThreadStreamEvent, None]:
    """Combine consecutive text deltas for one message part, for up to 33 ms."""
    loop = asyncio.get_running_loop()
    event = await anext(events, None)
    while event is not None:
        if not isinstance(event, ThreadItemUpdatedEvent) or not isinstance(
            event.update, AssistantMessageContentPartTextDelta
        ):
            yield event
            event = await anext(events, None)
            continue

        # Keep the SDK's original events intact. Limit both latency and batch size.
        part = event.update.model_copy()
        batch = event.model_copy(update={"update": part})
        deadline = loop.time() + BATCH_SECONDS
        flushed = asyncio.Event()

        read = asyncio.create_task(
            _collect_text(events, batch.item_id, part, deadline, flushed)
        )
        try:
            await asyncio.wait({read}, timeout=deadline - loop.time())
            # Freeze the batch before yielding, even while the read is pending.
            flushed.set()
            if read.cancelled():
                raise asyncio.CancelledError
            yield batch
            try:
                event = await read
            except StopAsyncIteration:
                return
        except (asyncio.CancelledError, GeneratorExit):
            read.cancel()
            await asyncio.gather(read, return_exceptions=True)
            raise
        if event is None:
            # Size or time limit reached without reading ahead.
            event = await anext(events, None)
