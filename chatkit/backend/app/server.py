"""ChatKit server that streams responses from a single assistant."""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncGenerator
from contextlib import aclosing, nullcontext
from typing import Any

from agents import Agent, Runner
from chatkit.agents import AgentContext, simple_to_agent_input, stream_agent_response
from chatkit.errors import CustomStreamError
from chatkit.server import ChatKitServer
from chatkit.types import ThreadMetadata, ThreadStreamEvent, UserMessageItem

from .memory_store import MemoryStore
from .streaming import batch_text_deltas

MAX_RECENT_ITEMS = 30
DEFAULT_MODEL = "gpt-6-luna"


def configured_model() -> str:
    model = os.environ.get("CHATKIT_MODEL", DEFAULT_MODEL)
    if not model or "/" in model or any(char.isspace() for char in model):
        raise ValueError(
            "Set CHATKIT_MODEL to a nonempty OpenAI model ID without whitespace "
            "or a provider prefix."
        )
    if model in {"gpt-4.1-mini", "gpt-4.1-mini-2025-04-14"}:
        logging.getLogger(__name__).warning(
            "%s is scheduled to shut down on January 14, 2027. "
            "See https://developers.openai.com/api/docs/deprecations",
            model,
        )
    return model


assistant_agent = Agent[AgentContext[dict[str, Any]]](
    model=configured_model(),
    name="Starter Assistant",
    instructions=(
        "You are a concise, helpful assistant. "
        "Keep replies short and focus on directly answering "
        "the user's request."
    ),
)


class StarterChatServer(ChatKitServer[dict[str, Any]]):
    """Server implementation that keeps conversation state in memory."""

    def __init__(self) -> None:
        super().__init__(MemoryStore())

    async def respond(
        self,
        thread: ThreadMetadata,
        input_user_message: UserMessageItem | None,
        context: dict[str, Any],
    ) -> AsyncGenerator[ThreadStreamEvent, None]:
        if not os.getenv("OPENAI_API_KEY", "").strip():
            raise CustomStreamError(
                "Set OPENAI_API_KEY in chatkit/.env.local and restart the server."
            )

        if input_user_message and not thread.title:
            # Make history searchable by eye without an extra model request.
            text = " ".join(part.text for part in input_user_message.content)
            thread.title = " ".join(text.split())[:64]

        items_page = await self.store.load_thread_items(
            thread.id,
            after=None,
            limit=MAX_RECENT_ITEMS,
            order="desc",
            context=context,
        )
        items = list(reversed(items_page.data))
        agent_input = await simple_to_agent_input(items)

        agent_context = AgentContext(
            thread=thread,
            store=self.store,
            request_context=context,
        )

        result = Runner.run_streamed(
            assistant_agent,
            agent_input,
            context=agent_context,
        )

        events = stream_agent_response(agent_context, result)
        # Close the batcher's pending read before closing the SDK generator.
        source = (
            aclosing(events) if isinstance(events, AsyncGenerator) else nullcontext()
        )
        async with source, aclosing(batch_text_deltas(events)) as stream:
            async for event in stream:
                yield event
