"""Exercise the streaming adapter without a model or browser."""

import asyncio
from contextlib import aclosing
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from chatkit.types import (
    AssistantMessageContentPartTextDelta,
    NoticeEvent,
    ThreadItemUpdatedEvent,
)

from app.streaming import MAX_BATCH_CHARS, batch_text_deltas


def text(value, item="msg_1", index=0):
    return ThreadItemUpdatedEvent(
        item_id=item,
        update=AssistantMessageContentPartTextDelta(content_index=index, delta=value),
    )


async def stream(*events):
    for event in events:
        yield event


class StreamingTests(IsolatedAsyncioTestCase):
    @patch("app.streaming.BATCH_SECONDS", 60)
    async def test_only_adjacent_text_for_the_same_part_is_combined(self):
        first = text("Hello")
        notice = NoticeEvent(level="info", message="Notice")
        events = stream(
            first,
            text(" 世界"),
            text("a", index=1),
            text("b", item="msg_2", index=1),
            notice,
            text("c", item="msg_2", index=1),
            text("!", item="msg_2", index=1),
        )
        self.assertEqual(
            [event async for event in batch_text_deltas(events)],
            [
                text("Hello 世界"),
                text("a", index=1),
                text("b", item="msg_2", index=1),
                notice,
                text("c!", item="msg_2", index=1),
            ],
        )
        self.assertEqual(first, text("Hello"))

    async def test_large_deltas_are_neither_split_nor_merged_past_the_limit(self):
        events = [text("a" * (MAX_BATCH_CHARS - 1)), text("bc"), text("x" * 5000)]
        self.assertEqual(
            [event async for event in batch_text_deltas(stream(*events))], events
        )

    @patch("app.streaming.BATCH_SECONDS", 60)
    async def test_ready_burst_uses_a_single_reader_for_the_batch(self):
        readers = set()
        scheduled = asyncio.Event()

        async def burst():
            for i in range(256):
                readers.add(asyncio.current_task())
                if i == 1:
                    asyncio.get_running_loop().call_soon(scheduled.set)
                yield text("x")
            self.assertTrue(scheduled.is_set())

        replies = [event async for event in batch_text_deltas(burst())]
        self.assertEqual(replies, [text("x" * 256)])
        # The caller reads the first event. One task can drain the rest.
        self.assertLessEqual(len(readers), 2)

    @patch("app.streaming.BATCH_SECONDS", 60)
    async def test_full_batch_is_emitted_before_requesting_more(self):
        advanced = False

        async def source():
            nonlocal advanced
            yield text("a" * (MAX_BATCH_CHARS - 1))
            yield text("b")
            advanced = True
            yield text("c")

        async with aclosing(batch_text_deltas(source())) as replies:
            first = await anext(replies)
            self.assertEqual(first, text("a" * (MAX_BATCH_CHARS - 1) + "b"))
            self.assertFalse(advanced)
            self.assertEqual(await anext(replies), text("c"))

    async def test_pause_flushes_text_and_keeps_the_read_alive(self):
        resume = asyncio.Event()

        async def paused():
            yield text("First")
            await resume.wait()
            yield text("Second")

        async with asyncio.timeout(2):
            replies = batch_text_deltas(paused())
            self.assertEqual(await anext(replies), text("First"))
            resume.set()
            self.assertEqual([event async for event in replies], [text("Second")])

    async def test_closing_a_paused_stream_cancels_the_pending_read(self):
        closed = asyncio.Event()

        async def paused():
            try:
                yield text("Partial")
                await asyncio.Event().wait()
            finally:
                closed.set()

        async with asyncio.timeout(2), aclosing(batch_text_deltas(paused())) as replies:
            self.assertEqual(await anext(replies), text("Partial"))
        self.assertTrue(closed.is_set())

    @patch("app.streaming.BATCH_SECONDS", 60)
    async def test_cancellation_while_collecting_a_batch_stops_the_read(self):
        reading = asyncio.Event()
        closed = asyncio.Event()

        async def paused():
            yield text("Partial")
            reading.set()
            try:
                await asyncio.Event().wait()
            finally:
                closed.set()

        async with asyncio.timeout(2):
            task = asyncio.create_task(anext(batch_text_deltas(paused())))
            await reading.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(closed.is_set())

    async def test_partial_text_precedes_a_stream_error(self):
        async def failing():
            yield text("Partial")
            raise RuntimeError("Stream failed")

        replies = batch_text_deltas(failing())
        self.assertEqual(await anext(replies), text("Partial"))
        with self.assertRaisesRegex(RuntimeError, "Stream failed"):
            await anext(replies)
