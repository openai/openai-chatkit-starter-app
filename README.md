# OpenAI ChatKit starter

Run [ChatKit](https://developers.openai.com/api/docs/guides/chatkit) with a React frontend and a Python agent on your own server. FastAPI streams replies from the OpenAI Responses API through the [Agents SDK](https://openai.github.io/openai-agents-python/). You can change the agent, model, and storage independently of the UI.

![ChatKit welcome screen with a message field and four editable prompts](chatkit/docs/starter.png)

## Quick start

Install Node.js 26 LTS with npm and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv manages the Python environment and downloads a compatible Python interpreter (3.11+) if needed.

From the repository root, run these commands in PowerShell, Windows Command Prompt, or a macOS or Linux terminal. If PowerShell blocks `npm.ps1`, use `npm.cmd` for the npm commands below.

```sh
cd chatkit
npm ci
```

If `.env.local` doesn't exist yet, copy `.env.example` to `.env.local` in the `chatkit/` directory. Set `OPENAI_API_KEY` there or in your shell. Keep the key on the server. Then start both servers from `chatkit/`.

```sh
npm run dev
```

Open [127.0.0.1:3000](http://127.0.0.1:3000). Choose a prompt to edit it or type your own message. The starter uses [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) to keep demo costs low. You can [choose another model](chatkit/README.md#choose-a-model) with `CHATKIT_MODEL`. Sending messages requires model access and incurs API charges.

The starter uses a temporary store per browser session. Restarting the server clears all chats. Before exposing it to other users, add authentication, access controls, and durable storage. See [configuration, local checks, and deployment](chatkit/README.md).

For a private network or a production build, see [deployment troubleshooting](chatkit/docs/deployment.md). For citations, downloads, or uploads, see [working with files](chatkit/docs/files.md).

## Coming from Managed ChatKit?

Agent Builder shut down on November 30, 2026. [Migrate your workflow](managed-chatkit/README.md) to the self-hosted starter. The frontend connects directly to your server's `/chatkit` endpoint.
