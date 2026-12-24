# Migrate from Managed ChatKit

[Agent Builder shut down on November 30, 2026](https://developers.openai.com/api/docs/guides/chatkit). ChatKit remains available with a server you run. Use the [self-hosted starter](../chatkit/) for new development.

## Move the agent

1. Follow OpenAI's [Agent Builder migration guide](https://developers.openai.com/api/docs/guides/agent-builder/migrate-from-agent-builder). Collect the instructions, tools, branches, and safety checks from your workflow or saved exports. A workflow ID alone cannot reproduce that behavior.
2. Start a clean copy of the [runnable example](../README.md#quick-start). Set the server's `OPENAI_API_KEY` and choose a [model](../chatkit/README.md#choose-a-model). Keep secrets out of the frontend.
3. Port your behavior into [the Python agent](../chatkit/backend/app/server.py). The sample implements one text assistant. Add your tools and routing with the [Agents SDK](https://openai.github.io/openai-agents-python/), then test each branch with representative inputs.

## Replace the session exchange

| Old integration | Self-hosted integration |
| --- | --- |
| `VITE_CHATKIT_WORKFLOW_ID` or `CHATKIT_WORKFLOW_ID` | Remove the workflow ID. Your backend runs the agent. |
| `POST /api/create-session` and `/v1/chatkit/sessions` | Route `POST /chatkit` to [FastAPI](../chatkit/backend/app/main.py) and allow streaming responses. |
| `api.getClientSecret` and client secret refresh | Set `api.url` and `api.domainKey` in [the React component](../chatkit/frontend/src/components/ChatKitPanel.tsx). |
| `VITE_API_URL`, `VITE_CHATKIT_API_BASE`, or the old `CHATKIT_API_BASE` | Remove these overrides for local development. The starter uses a same-origin proxy. |
| Hosted user IDs and threads | Authenticate users on your server and implement a [user-scoped store](https://openai.github.io/chatkit-python/). |

For an existing React app, keep your ChatKit customization and replace the API options.

```tsx
const chatkit = useChatKit({
  api: {
    url: "/chatkit",
    domainKey: import.meta.env.VITE_CHATKIT_API_DOMAIN_KEY,
  },
});
```

Set a nonempty development value for the public domain key on localhost. Before deployment, [register the frontend domain](https://platform.openai.com/settings/organization/security/domain-allowlist) and use its issued key.

## Verify the change

Send two related messages, reload the page, and reopen the conversation from **History**. Verify that a second browser profile cannot see it. Check that your server receives `/chatkit` requests and that the browser no longer calls `/api/create-session`.

The starter doesn't import hosted conversations. Its anonymous browser cookie and in-memory storage are for local development. Follow the [deployment checklist](../chatkit/README.md#customize-and-deploy) before serving users.
