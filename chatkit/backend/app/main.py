"""Same-origin endpoint for the ChatKit web component."""

from __future__ import annotations

from collections.abc import AsyncIterator
from secrets import token_urlsafe

from chatkit.server import StreamingResult
from chatkit.store import NotFoundError
from chatkit.types import ErrorEvent
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from pydantic import ValidationError

from .memory_store import ThreadNotFoundError
from .server import StarterChatServer

app = FastAPI(title="ChatKit Starter API")

# Local demo only. Each browser gets a separate in-memory store. In production,
# authenticate the user and scope every storage operation to that identity.
SESSION_COOKIE = "chatkit_session"
sessions: dict[str, StarterChatServer] = {}


async def stream_events(result: StreamingResult) -> AsyncIterator[bytes]:
    # ChatKit loads an existing thread lazily, after HTTP headers have been sent.
    try:
        async for event in result:
            yield event
    except ThreadNotFoundError:
        error = ErrorEvent(
            allow_retry=False,
            message=(
                "This conversation is no longer available. "
                "Check that this site can save cookies, then start a new chat."
            ),
        )
        yield f"data: {error.model_dump_json()}\n\n".encode()


@app.post("/chatkit")
async def chatkit_endpoint(request: Request) -> Response:
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Cross-site requests are not supported")

    session_id = request.cookies.get(SESSION_COOKIE, "")
    server = sessions.get(session_id) or StarterChatServer()

    try:
        result = await server.process(await request.body(), {"request": request})
    except ValidationError as exc:
        raise HTTPException(400, "Invalid ChatKit request") from exc
    except NotFoundError as exc:
        raise HTTPException(404, "Conversation not found") from exc

    response: Response
    if isinstance(result, StreamingResult):
        response = StreamingResponse(
            stream_events(result), media_type="text/event-stream"
        )
    else:
        response = Response(content=result.json, media_type="application/json")

    response.headers["Cache-Control"] = "no-store"
    if isinstance(response, StreamingResponse):
        response.headers["X-Accel-Buffering"] = "no"
    if session_id not in sessions:
        session_id = token_urlsafe()
        sessions[session_id] = server
        response.set_cookie(
            SESSION_COOKIE,
            session_id,
            httponly=True,
            samesite="lax",
            secure=request.url.scheme == "https",
        )
    return response
