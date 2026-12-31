"""Exercise the ChatKit protocol without credentials or network calls."""

import json
import os
from datetime import datetime
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import patch

from chatkit.server import StreamingResult
from chatkit.store import NotFoundError
from chatkit.types import (
    AssistantMessageContent,
    AssistantMessageContentPartTextDelta,
    AssistantMessageItem,
    ThreadItemAddedEvent,
    ThreadItemDoneEvent,
    ThreadItemUpdatedEvent,
)
from fastapi.testclient import TestClient

from app.main import app, sessions, stream_events
from app.server import StarterChatServer, configured_model


async def reply(context, result):
    item = AssistantMessageItem(
        id=context.generate_id("message"),
        thread_id=context.thread.id,
        created_at=datetime.now(),
        content=[AssistantMessageContent(text="")],
    )
    yield ThreadItemAddedEvent(item=item)
    for char in "A test reply":
        yield ThreadItemUpdatedEvent(
            item_id=item.id,
            update=AssistantMessageContentPartTextDelta(content_index=0, delta=char),
        )
        item.content[0].text += char
    yield ThreadItemDoneEvent(item=item)


def send(client, text, thread_id=None):
    params = {
        "input": {
            "content": [{"type": "input_text", "text": text}],
            "attachments": [],
            "inference_options": {},
        }
    }
    operation = "threads.create"
    if thread_id:
        params["thread_id"] = thread_id
        operation = "threads.add_user_message"
    response = client.post("/chatkit", json={"type": operation, "params": params})
    response.raise_for_status()
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["x-accel-buffering"] == "no"
    return [
        json.loads(line[6:])
        for line in response.iter_lines()
        if line.startswith("data: ")
    ]


class ChatKitTests(TestCase):
    def setUp(self):
        self.addCleanup(sessions.clear)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_model_selection(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(configured_model(), "gpt-6-luna")
            for model in ["gpt-6.2-sol", "gpt-6.3-astra", "my-model"]:
                with self.subTest(model=model):
                    os.environ["CHATKIT_MODEL"] = model
                    self.assertEqual(configured_model(), model)
            for invalid in ["", " ", "a b", "provider/model"]:
                os.environ["CHATKIT_MODEL"] = invalid
                with self.assertRaises(ValueError):
                    configured_model()

    @patch.dict(os.environ, OPENAI_API_KEY="")
    def test_missing_key(self):
        events = send(self.client, "Hello")
        self.assertEqual(events[-1]["type"], "error")
        self.assertIn("OPENAI_API_KEY", events[-1]["message"])

    @patch.dict(os.environ, OPENAI_API_KEY="test")
    @patch("app.server.stream_agent_response", reply)
    @patch("app.server.Runner.run_streamed")
    def test_lost_session_during_followup(self, run):
        thread_id = send(self.client, "Private message")[0]["thread"]["id"]
        self.client.cookies.clear()
        # The SDK logs a missing thread before passing the error to the app.
        with self.assertLogs("chatkit", level="ERROR") as logs:
            events = send(self.client, "Hello again", thread_id)
        self.assertNotIn(thread_id, "\n".join(logs.output))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "error")
        self.assertFalse(events[0]["allow_retry"])
        self.assertIn("new chat", events[0]["message"])
        self.assertNotIn(thread_id, events[0]["message"])
        run.assert_called_once()

        fresh_id = send(self.client, "New chat")[0]["thread"]["id"]
        self.assertNotEqual(fresh_id, thread_id)
        listing = {"type": "threads.list", "params": {}}
        threads = self.client.post("/chatkit", json=listing).json()["data"]
        self.assertEqual([thread["id"] for thread in threads], [fresh_id])

    @patch.dict(os.environ, OPENAI_API_KEY="test")
    @patch("app.server.stream_agent_response", reply)
    @patch("app.server.Runner.run_streamed")
    def test_foreign_thread_does_not_disrupt_an_existing_session(self, run):
        private_id = send(self.client, "Private")[0]["thread"]["id"]
        with TestClient(app) as other:
            own_id = send(other, "Separate")[0]["thread"]["id"]
            with self.assertLogs("chatkit", level="ERROR"):
                events = send(other, "Wrong session", private_id)
            self.assertEqual([e["type"] for e in events], ["error"])
            self.assertNotIn(private_id, events[0]["message"])
            send(other, "Continue", own_id)
            self.assertEqual(run.call_count, 3)
            listing = {"type": "threads.list", "params": {}}
            threads = other.post("/chatkit", json=listing).json()["data"]
            self.assertEqual([thread["id"] for thread in threads], [own_id])

    @patch.dict(os.environ, OPENAI_API_KEY="test")
    @patch("app.server.stream_agent_response", reply)
    @patch("app.server.Runner.run_streamed")
    def test_conversation(self, run):
        with patch("app.streaming.BATCH_SECONDS", 60):
            events = send(self.client, "Remember blue")
        updates = [e["update"] for e in events if e["type"] == "thread.item.updated"]
        self.assertEqual([update["delta"] for update in updates], ["A test reply"])
        thread_id = events[0]["thread"]["id"]
        send(self.client, "Which color?", thread_id)
        for call in run.call_args_list:
            self.assertEqual(call.args[0].model, configured_model())
        self.assertEqual(
            [item["role"] for item in run.call_args.args[1]],
            ["user", "assistant", "user"],
        )

        listing = {"type": "threads.list", "params": {}}
        get = {"type": "threads.get_by_id", "params": {"thread_id": thread_id}}
        with TestClient(app) as other_browser:
            self.assertEqual(
                other_browser.post("/chatkit", json=listing).json()["data"], []
            )
            self.assertEqual(other_browser.post("/chatkit", json=get).status_code, 404)

        response = self.client.post("/chatkit", json=get)
        self.assertNotIn("x-accel-buffering", response.headers)
        thread = response.json()
        self.assertEqual(thread["title"], "Remember blue")
        self.assertEqual(
            [item["content"][0]["text"] for item in thread["items"]["data"]],
            ["Remember blue", "A test reply", "Which color?", "A test reply"],
        )

    def test_cross_site_request(self):
        response = self.client.post(
            "/chatkit",
            json={"type": "threads.list", "params": {}},
            headers={"Sec-Fetch-Site": "cross-site"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(sessions)

    def test_invalid_request(self):
        self.assertEqual(self.client.post("/chatkit", json={}).status_code, 400)


class StreamTests(IsolatedAsyncioTestCase):
    @patch.dict(os.environ, OPENAI_API_KEY="test")
    @patch("app.server.Runner.run_streamed")
    async def test_delete_during_reply_keeps_thread_and_items_deleted(self, run):
        create = {
            "type": "threads.create",
            "params": {
                "input": {
                    "content": [{"type": "input_text", "text": "A new chat"}],
                    "attachments": [],
                    "inference_options": {},
                }
            },
        }

        for boundary in (ThreadItemAddedEvent, ThreadItemDoneEvent):
            server = StarterChatServer()

            async def delete_during_reply(
                context, result, boundary=boundary, server=server
            ):
                async for event in reply(context, result):
                    if isinstance(event, boundary):
                        delete = {
                            "type": "threads.delete",
                            "params": {"thread_id": context.thread.id},
                        }
                        await server.process(json.dumps(delete).encode(), {})
                    yield event

            with (
                self.subTest(boundary=boundary),
                patch("app.server.stream_agent_response", delete_during_reply),
            ):
                stream = await server.process(json.dumps(create).encode(), {})
                assert isinstance(stream, StreamingResult)
                if boundary is ThreadItemAddedEvent:
                    with self.assertLogs("chatkit", level="ERROR"):
                        events = [chunk async for chunk in stream_events(stream)]
                    self.assertEqual(json.loads(events[-1][6:])["type"], "error")
                else:
                    events = [chunk async for chunk in stream_events(stream)]
                thread_id = json.loads(events[0][6:])["thread"]["id"]
                threads = await server.store.load_threads(10, None, "desc", {})
                items = await server.store.load_thread_items(
                    thread_id, None, 10, "asc", {}
                )
                self.assertEqual(threads.data, [])
                self.assertEqual(items.data, [])

    async def test_unrelated_store_errors_are_not_reported_as_lost_sessions(self):
        async def missing_item():
            yield b"data: first event\n\n"
            raise NotFoundError("Missing item")

        stream = stream_events(StreamingResult(missing_item()))
        self.assertEqual(await anext(stream), b"data: first event\n\n")
        with self.assertRaisesRegex(NotFoundError, "Missing item"):
            await anext(stream)
