"""Exercise history pagination across deletions."""

from datetime import datetime
from unittest import IsolatedAsyncioTestCase

from chatkit.types import AssistantMessageItem, Page, ThreadMetadata

from app.memory_store import MemoryStore


class MemoryStoreTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = MemoryStore()
        for second, name in enumerate("ABCD"):
            created_at = datetime(2026, 1, 1, second=second)
            thread = ThreadMetadata(id=name, created_at=created_at)
            await self.store.save_thread(thread, {})
            item = AssistantMessageItem(
                id=f"msg_{name}", thread_id="A", created_at=created_at, content=[]
            )
            await self.store.add_thread_item("A", item, {})

    async def test_deleted_thread_cursor_ends_pagination(self):
        first = await self.store.load_threads(2, None, "asc", {})
        self.assertEqual([thread.id for thread in first.data], ["A", "B"])
        self.assertTrue(first.has_more)
        self.assertEqual(first.after, "B")

        await self.store.delete_thread("B", {})
        page = await self.store.load_threads(2, first.after, "asc", {})
        self.assertEqual(page, Page(data=[], has_more=False, after=None))

    async def test_deleted_item_cursor_ends_pagination(self):
        first = await self.store.load_thread_items("A", None, 2, "desc", {})
        self.assertEqual([item.id for item in first.data], ["msg_D", "msg_C"])
        self.assertTrue(first.has_more)
        self.assertEqual(first.after, "msg_C")

        await self.store.delete_thread_item("A", "msg_C", {})
        page = await self.store.load_thread_items("A", first.after, 2, "desc", {})
        self.assertEqual(page, Page(data=[], has_more=False, after=None))

    async def test_valid_thread_cursor_advances_pagination(self):
        page = await self.store.load_threads(2, "A", "asc", {})
        self.assertEqual([thread.id for thread in page.data], ["B", "C"])
        self.assertTrue(page.has_more)
        self.assertEqual(page.after, "C")

    async def test_deleting_another_item_preserves_the_cursor(self):
        first = await self.store.load_thread_items("A", None, 2, "desc", {})
        await self.store.delete_thread_item("A", "msg_D", {})

        page = await self.store.load_thread_items("A", first.after, 2, "desc", {})
        self.assertEqual([item.id for item in page.data], ["msg_B", "msg_A"])
        self.assertFalse(page.has_more)
        self.assertIsNone(page.after)

    async def test_unknown_cursor_does_not_restart_pagination(self):
        for after in ("", "unknown"):
            with self.subTest(after=after):
                page = await self.store.load_threads(2, after, "asc", {})
                self.assertEqual(page, Page(data=[], has_more=False, after=None))
