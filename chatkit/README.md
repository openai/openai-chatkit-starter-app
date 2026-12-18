# ChatKit Starter

Minimal Vite + React UI paired with a FastAPI backend that forwards chat
requests to OpenAI through the ChatKit server library.

## Quick start

```bash
npm install
npm run dev
```

What happens:

- `npm run dev` starts the FastAPI backend on `127.0.0.1:8000` and the Vite
  frontend on `127.0.0.1:3000` with a proxy at `/chatkit`.

## Required environment

- `OPENAI_API_KEY` (backend)
- `CHATKIT_MODEL` (optional, backend only). See [Choose a model](#choose-a-model).
- `VITE_CHATKIT_API_URL` (optional, defaults to `/chatkit`)
- `VITE_CHATKIT_API_DOMAIN_KEY` (optional, defaults to `domain_pk_localhost_dev`)

Set `OPENAI_API_KEY` in your shell or in `.env.local` at the repo root before
running the backend. Register a production domain key in the OpenAI dashboard
and set `VITE_CHATKIT_API_DOMAIN_KEY` when deploying.

## Choose a model

The starter's default model and its dated snapshot are
[scheduled to shut down on January 14, 2027](https://developers.openai.com/api/docs/deprecations).
The startup warning names the affected ID. If you leave `CHATKIT_MODEL`
unset, the backend keeps the default. It never switches models automatically.

1. Review the recommended replacement in the shutdown schedule and compare
   [pricing](https://developers.openai.com/api/docs/pricing). Choose a
   [model](https://developers.openai.com/api/docs/models) that supports streaming
   text with the Responses API and any tools you've added.
2. [Check model access](https://developers.openai.com/api/docs/guides/rate-limits#model-availability)
   using the backend's API key, organization, and project.
3. From `chatkit/`, replace `YOUR_MODEL_ID` with the exact API model ID and
   restart the app. Restarting clears the starter's in-memory conversations.

   ```bash
   CHATKIT_MODEL=YOUR_MODEL_ID npm run dev
   ```

   You can also set both variables in `chatkit/.env.local`. The launcher skips
   that file if you export `OPENAI_API_KEY`. A shell value for `CHATKIT_MODEL`
   takes precedence. The backend rejects empty IDs, whitespace, and provider
   prefixes.
4. Test a new conversation before routing traffic to the model. API usage
   charges apply. Tell the assistant a color, then ask which color you chose.
   Check that both replies finish streaming and the second names the right
   color. Try a typical request and test any tools your app needs. If a
   reply fails, check the backend logs and model access before retrying.

## Customize

- Update UI and connection settings in `frontend/src/lib/config.ts`.
- Adjust layout in `frontend/src/components/ChatKitPanel.tsx`.
- Swap the in-memory store in `backend/app/server.py` for persistence.
