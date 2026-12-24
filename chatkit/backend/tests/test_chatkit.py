"""Exercise the ChatKit protocol without credentials or network calls."""

import json
import os
from datetime import datetime
from unittest import TestCase
from unittest.mock import patch

from chatkit.types import (
    AssistantMessageContent,
    AssistantMessageContentPartTextDelta,
    AssistantMessageItem,
    ThreadItemAddedEvent,
    ThreadItemDoneEvent,
    ThreadItemUpdatedEvent,
)
from fastapi.testclient import TestClient

from app.main import app, sessions
from app.server import configured_model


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
