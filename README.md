# OpenAI ChatKit starter

Run [ChatKit](https://developers.openai.com/api/docs/guides/chatkit) with a React frontend and a Python agent on your own server. FastAPI streams replies from the OpenAI Responses API through the [Agents SDK](https://openai.github.io/openai-agents-python/). You can change the agent, model, and storage independently of the UI.

![ChatKit welcome screen with a message field and four editable prompts](chatkit/docs/starter.png)

## Quick start

Install Node.js 26 LTS with npm, [uv](https://docs.astral.sh/uv/getting-started/installation/), and Bash. uv manages the Python environment and downloads a compatible Python interpreter (3.11+) if needed. Run these commands from the repository root.

```sh
cd chatkit
npm ci
cp -n .env.example .env.local
```

Set `OPENAI_API_KEY` in `chatkit/.env.local` or export it in your shell. Keep the key on the server. Then run the following from `chatkit/`.

```sh
npm run dev
```

Open [127.0.0.1:3000](http://127.0.0.1:3000). Choose a prompt to edit it or type your own message. The starter uses [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) to keep demo costs low. You can [choose another model](chatkit/README.md#choose-a-model) with `CHATKIT_MODEL`. Sending messages requires model access and incurs API charges.

The starter uses a temporary store per browser session. Restarting the server clears all chats. Before exposing it to other users, add authentication, access controls, and durable storage. See [configuration, local checks, and deployment](chatkit/README.md).

## Coming from Managed ChatKit?

Agent Builder shut down on November 30, 2026. [Migrate your workflow](managed-chatkit/README.md) to the self-hosted starter. The frontend connects directly to your server's `/chatkit` endpoint.
