"""ChatKit server that streams responses from a single assistant."""

from __future__ import annotations

import logging
import os
from typing import Any, AsyncIterator

from agents import Runner
from chatkit.agents import AgentContext, simple_to_agent_input, stream_agent_response
from chatkit.server import ChatKitServer
from chatkit.types import ThreadMetadata, ThreadStreamEvent, UserMessageItem

from .memory_store import MemoryStore
from agents import Agent


MAX_RECENT_ITEMS = 30
DEPRECATED_MODEL = "gpt-4.1-mini"
MODEL = os.environ.get("CHATKIT_MODEL", DEPRECATED_MODEL)
if not MODEL or "/" in MODEL or any(char.isspace() for char in MODEL):
    raise ValueError(
        "Set CHATKIT_MODEL to a nonempty OpenAI model ID without whitespace "
        "or a provider prefix."
    )
if MODEL in (DEPRECATED_MODEL, f"{DEPRECATED_MODEL}-2025-04-14"):
    logging.getLogger(__name__).warning(
        "%s is scheduled to shut down on January 14, 2027. "
        "Set CHATKIT_MODEL to a model your project can use and test a conversation. "
        "See https://developers.openai.com/api/docs/deprecations",
        MODEL,
    )


assistant_agent = Agent[AgentContext[dict[str, Any]]](
    model=MODEL,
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
        self.store: MemoryStore = MemoryStore()
        super().__init__(self.store)

    async def respond(
        self,
        thread: ThreadMetadata,
        item: UserMessageItem | None,
        context: dict[str, Any],
    ) -> AsyncIterator[ThreadStreamEvent]:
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

        async for event in stream_agent_response(agent_context, result):
            yield event
