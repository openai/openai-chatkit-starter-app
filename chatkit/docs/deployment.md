# Troubleshoot a ChatKit deployment

The browser loads the frontend and the ChatKit script, then sends requests to `/chatkit` on the frontend’s origin. FastAPI runs the agent. If you see `/api/create-session` or a workflow ID in your setup, start with the [migration guide](../../managed-chatkit/README.md).

## Establish a local baseline

From `chatkit/`, stop any running starter processes, unset `CHATKIT_API_BASE`, then run `npm ci` and `npm run test:startup`. This checks both local servers and a thread-list request through Vite without calling a model. It does not test your deployed proxy, browser, or model access.

## Deploy the two parts

1. **Build the frontend.** Register the exact [frontend domain](https://platform.openai.com/settings/organization/security/domain-allowlist) and set its public key in `VITE_CHATKIT_API_DOMAIN_KEY` before building. From `chatkit/`, run `npm ci` and `npm run build`. Serve `frontend/dist/` over HTTPS. A new hostname may require a new registration and rebuild. Keep `OPENAI_API_KEY` on the backend.
2. **Run the backend.** A static host cannot run the Python agent. Use a service that supports streaming HTTP responses. Route `POST /chatkit` to FastAPI on the same origin the browser uses. Keep the default `VITE_CHATKIT_API_URL=/chatkit`. The Vite proxy and `CHATKIT_API_BASE` apply only during development.
3. **Protect the service.** Before granting access, authenticate users, authorize reads and writes, rate-limit requests, and replace the in-memory store. The demo cookie is only a session identifier. Anyone who can reach the unprotected API can spend your API quota.

For an intranet, test from a user’s machine. Check DNS, certificate trust, and whether the origin can be registered. Browsers need access to the [ChatKit script](../frontend/index.html) and its embedded resources. The backend needs access to the OpenAI API. Private DNS alone does not provide either connection. Work with your network administrator if a resource is blocked. You can keep the app private.

### Example Nginx route

This example assumes an HTTPS server with access controls already in place and FastAPI listening on loopback. Keep this route separate from any fallback that serves `index.html`.

```nginx
location = /chatkit {
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_buffering off;
}
```

Trust forwarded headers only from your proxy. Verify that FastAPI sees HTTPS so it sets the session cookie’s `Secure` flag. Check buffering and timeouts at every intermediary, including a load balancer or CDN.

If the console shows `Error handling thread event` with React error #185, check when events reach the browser. A proxy that releases an entire reply at once can overwhelm ChatKit’s renderer. The starter groups adjacent text updates for up to 33 ms and sends `X-Accel-Buffering: no` for Nginx. Other proxies may need their own streaming settings. Compare the same prompt locally and through the proxy.

## Find the first failing step

Open the browser’s Network panel and reload the page. Inspect requests in order.

| Symptom                                        | Check                                                                                                                                                                                                                                                    |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The page or a built asset returns 404          | Verify the host’s project root, build command, and output folder. The output is `chatkit/frontend/dist/` relative to the repository root.                                                                                                                |
| The page loads but ChatKit never becomes ready | Check the script at `https://cdn.platform.openai.com/deployments/chatkit/chatkit.js`, embedded frame requests, and domain verification. Distinguish an enforced block from a report-only CSP warning.                                                    |
| The API returns 404, 405, or HTML              | Check the proxy path and method. A request with JSON body `{"type":"threads.list","params":{}}` should return JSON containing a `data` array. A 200 with the app’s HTML usually means the frontend fallback handled the request.                         |
| A reply fails after an HTTP 200                | Inspect the last event in the `text/event-stream` response. Check the backend’s API key and model access. A successful thread listing does not exercise a model.                                                                                         |
| The entire reply arrives at once               | Check that the proxy forwards streaming responses as they arrive and the hosting platform supports them.                                                                                                                                                 |
| History disappears                             | Check whether the browser accepts the first `chatkit_session` cookie and returns it on the next request. Check the scheme and origin. A restart, reload of the Python process, or switch to a different worker also loses access to process-local state. |

To verify history, send a message, reload the page, and reopen that conversation. In a separate browser profile, verify that the conversation is absent. Sending messages uses your OpenAI account and may incur charges.

If you need help, report the revision, host setup, browser version, failing path, status, and a short sanitized error. Never paste keys, cookies, client secrets, private chats, or raw network captures.
