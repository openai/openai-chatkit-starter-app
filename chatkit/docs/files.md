# Working with files

The starter runs one text assistant. [The agent](../backend/app/server.py) has no file tools, and [the demo store](../backend/app/memory_store.py) does not implement attachments. Decide which kind of file your app needs before adding a button or link.

| User goal                            | What the application needs                                                                                                                                                 |
| ------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Open a source cited in an answer     | Resolve the citation to a document the signed-in user may read. A filename is display text and may be ambiguous.                                                           |
| Download a generated report or chart | Collect the tool’s output on the server while it is available. Save the bytes or an authorized reference and give the UI a download URL.                                   |
| Attach a file to a message           | Implement an attachment store and the corresponding ChatKit store methods, then enable uploads. Validate ownership, size, and allowed types, and define when files expire. |

## Serve a small generated file

The following example serves a plain-text report that your application has already generated. It illustrates the authorization check for an individual download. It does not turn on Code Interpreter, provide sign-in, or make the in-memory starter suitable for production.

Add the route to [app/main.py](../backend/app/main.py), where `app` and the FastAPI imports already exist. Your authentication middleware must set `request.state.user_id` to a trusted, nonempty string after verifying the user. Without it, the route returns 401. Never take the user ID from a query parameter, model output, or the anonymous demo cookie.

```python
from uuid import UUID, uuid4

reports: dict[tuple[str, UUID], bytes] = {}


def save_report(user_id: str, text: str) -> str:
    report_id = uuid4()
    reports[user_id, report_id] = text.encode("utf-8")
    return f"/reports/{report_id}"


@app.get("/reports/{report_id}")
async def download_report(report_id: UUID, request: Request) -> Response:
    user_id = getattr(request.state, "user_id", None)
    if not isinstance(user_id, str) or not user_id:
        raise HTTPException(401, "Sign in to download reports")
    content = reports.get((user_id, report_id))
    if content is None:
        raise HTTPException(404, "Report not found")
    return Response(
        content=content,
        media_type="text/plain",
        headers={
            "Content-Disposition": 'attachment; filename="report.txt"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
```

After generating a report, call `save_report(request.state.user_id, text)` on the authenticated server. Use the returned path as a link on your app’s own origin. Route `/reports/` to FastAPI as well as [the chat route](deployment.md#example-nginx-route). A direct link works with same-origin session authentication. If your app uses authorization headers, use the app’s authenticated download client instead. Never put credentials in the URL.

Before deploying, replace the dictionary with a durable store that enforces the same ownership check. Limit file sizes and retention, and stream large files. Keep provider credentials and file retrieval on the server. Never open a filesystem path supplied by a user or returned in model text.

## Verify access

1. Generate a report as one user. Its link should return the expected bytes as an attachment.
2. Open the same link as a second user. Expect 404, just as for an unknown report ID.
3. Sign out and request the link again. Expect 401.

If a link does nothing, inspect the browser’s Network panel. No request means the UI needs a link or action handler. A response containing HTML often means the static site handled the request. For upload and widget examples, see the [ChatKit Python SDK](https://openai.github.io/chatkit-python/) and [advanced samples](https://github.com/openai/openai-chatkit-advanced-samples).
