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
        while True:
            if len(part.delta) >= MAX_BATCH_CHARS or loop.time() >= deadline:
                yield batch
                event = await anext(events, None)
                break

            read = asyncio.ensure_future(anext(events, None))
            try:
                done, _ = await asyncio.wait({read}, timeout=deadline - loop.time())
                if not done or read.exception() is not None:
                    # Flush before a pause or error without cancelling the SDK read.
                    yield batch
                    event = await read
                    break
            except (asyncio.CancelledError, GeneratorExit):
                read.cancel()
                await asyncio.gather(read, return_exceptions=True)
                raise

            event = read.result()
            if (
                not isinstance(event, ThreadItemUpdatedEvent)
                or not isinstance(event.update, AssistantMessageContentPartTextDelta)
                or event.item_id != batch.item_id
                or event.update.content_index != part.content_index
                or len(part.delta) + len(event.update.delta) > MAX_BATCH_CHARS
            ):
                yield batch
                break
            part.delta += event.update.delta
