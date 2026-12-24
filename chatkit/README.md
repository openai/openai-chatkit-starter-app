# Self-hosted ChatKit

Follow the [quick start](../README.md#quick-start) to run the app. Run the commands below from `chatkit/`.

## How a message travels

1. [Welcome.tsx](frontend/src/components/Welcome.tsx) sends the first message through `useChatKit`. [ChatKitPanel.tsx](frontend/src/components/ChatKitPanel.tsx) renders the conversation, composer, and history with the ChatKit web component.
2. Vite proxies `POST /chatkit` to FastAPI on `127.0.0.1:8000`. [The endpoint](backend/app/main.py) selects a browser session and passes the request to the ChatKit Python SDK.
3. [StarterChatServer](backend/app/server.py) loads up to 30 recent items in chronological order and streams the agent's reply as server-sent events. ChatKit stores the messages and serves history requests as JSON.

## Configure the app

Put these values in `.env.local` or export them before starting the app. Shell variables take precedence. Restart both processes after changing settings.

| Variable                      | Default                   | Purpose                                                                                                                                              |
| ----------------------------- | ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `OPENAI_API_KEY`              | Required for replies      | Server-side [OpenAI API key](https://platform.openai.com/api-keys).                                                                                  |
| `CHATKIT_MODEL`               | `gpt-6-luna`              | Server-side model ID.                                                                                                                                |
| `VITE_CHATKIT_API_URL`        | `/chatkit`                | Browser endpoint. Keep it on the same origin to use the session cookie.                                                                              |
| `VITE_CHATKIT_API_DOMAIN_KEY` | `domain_pk_localhost_dev` | Public development key. [Register your frontend domain](https://platform.openai.com/settings/organization/security/domain-allowlist) for deployment. |

Vite exposes `VITE_*` values to the browser. Never prefix a secret with `VITE_`.

### Start the development servers

`npm run dev` starts both servers. `npm run backend` starts just FastAPI with auto-reload. Both commands use `uv run --locked` to create or update `backend/.venv` from `backend/uv.lock`.

Set `CHATKIT_PORT` in your shell so FastAPI and the Vite proxy use the same port. The default is `8000`. To use port `8010`, run these commands one line at a time in the same terminal.

| Shell          | Set the port                 | Start both servers |
| -------------- | ---------------------------- | ------------------ |
| PowerShell     | `$env:CHATKIT_PORT = "8010"` | `npm.cmd run dev`  |
| Command Prompt | `set "CHATKIT_PORT=8010"`    | `npm run dev`      |
| Bash or Zsh    | `export CHATKIT_PORT=8010`   | `npm run dev`      |

To connect the UI to a separately running backend, set `CHATKIT_API_BASE` in your shell to its URL (for example, `http://127.0.0.1:8010`) and run `npm run frontend`. Both launcher overrides are shell settings. Changes to these variables in `.env.local` won't reconfigure the proxy.

## Choose a model

The starter uses one model for the whole conversation. Leave `CHATKIT_MODEL` unset for a low-cost demo, or choose a model based on [OpenAI’s model selection guide](https://developers.openai.com/api/docs/guides/model-selection).

- [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) (`gpt-6-luna`, default) works well for short, focused requests and frequent testing.
- [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) (`gpt-6.2-sol`) is the recommended starting point for general chat, writing, and everyday coding.
- [GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) (`gpt-6.3-astra`) is suited to complex coding, design, and research tasks.

To try Sol, set `CHATKIT_MODEL` in your shell as shown for `CHATKIT_PORT` above. In Bash or Zsh you can also set it for a single run.

```sh
CHATKIT_MODEL=gpt-6.2-sol npm run dev
```

For a persistent choice, set `CHATKIT_MODEL` in `.env.local`. Use the exact API model ID without whitespace or a provider prefix. Check [project access](https://developers.openai.com/api/docs/guides/rate-limits#model-availability), [pricing](https://developers.openai.com/api/docs/pricing), streaming Responses API support, and compatibility with any tools you've added.

If you previously set `gpt-4.1-mini` or its dated snapshot, remove that override to use Luna. OpenAI [lists Luna as the replacement and January 14, 2027 as the shutdown date](https://developers.openai.com/api/docs/deprecations).

Test a new conversation with “Remember that my color is blue.” Then ask “Which color did I choose?” Check that both replies stream, that the second mentions blue, and that you can reopen the conversation from **History**. A failed request never switches to another model automatically.

## Customize and deploy

See [deployment troubleshooting](docs/deployment.md) for private networks, proxies, and missing history. See [working with files](docs/files.md) for citations, generated files, and an example download route.

- Edit the example prompts in [Welcome.tsx](frontend/src/components/Welcome.tsx) and the ChatKit options in [ChatKitPanel.tsx](frontend/src/components/ChatKitPanel.tsx). File uploads require an attachment store and are off by default.
- Change the instructions and tools in [server.py](backend/app/server.py). See [custom ChatKit integrations](https://developers.openai.com/api/docs/guides/custom-chatkit).
- The demo creates an anonymous session using an HTTP-only cookie. Anyone with access to the endpoint can use your API quota. Authenticate requests, rate-limit usage, and authorize every read and write against the signed-in user before deployment.
- Replace [MemoryStore](backend/app/memory_store.py) with durable, user-scoped storage. Sessions and threads live in one process, have no eviction policy, and disappear on reload or restart.
- `npm run build` type-checks the app and creates `frontend/dist/`. Serve it over HTTPS, route `/chatkit` to FastAPI on the same origin with response buffering disabled, and allow the [ChatKit script](frontend/index.html) from OpenAI's CDN. The Vite proxy runs only during development.

## Local checks

CI runs the following checks on pull requests and pushes to `main`. All tests run without an API key.

### Frontend

Use TypeScript 7 and ES modules for frontend and Node code. CI checks source file extensions, and Biome flags CommonJS syntax. Vitest exercises the React integration with a stand-in for the ChatKit web component. The build type-checks the app, tests, and Vite config before bundling.

```sh
npm ci
npm run format:check
npm run lint
npm test
npm run build
```

Use `npm run format` to apply formatting or `npm run typecheck` to check types without building.

### Startup

After `npm ci`, run `npm run test:startup` with both servers stopped and `CHATKIT_API_BASE` unset. This starts `npm run dev`, checks the page and API, requests an empty thread list through Vite, and stops both servers. CI runs this check on Windows and Linux with `CHATKIT_PORT` set to `8010`.

### Backend

Run Ruff, ty, and the Python tests in the locked uv environment.

```sh
cd backend
uv sync --locked
uv run --locked ruff format --check app tests
uv run --locked ruff check app tests
uv run --locked ty check app tests
uv run --locked python -m unittest discover -s tests -v
```

Use `uv run --locked ruff format app tests` to apply formatting. When changing dependencies, run `uv add` or `uv add --dev` from `backend/` and commit both `pyproject.toml` and `uv.lock`.
