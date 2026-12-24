import assert from "node:assert/strict";
import { setTimeout as delay } from "node:timers/promises";

const frontend = "http://127.0.0.1:3000";
const backend = `http://127.0.0.1:${Number(process.env.CHATKIT_PORT || "8000")}`;
assert.equal(process.env.CHATKIT_API_BASE, undefined, "Unset CHATKIT_API_BASE");

async function waitForServer(url: string) {
  const deadline = Date.now() + 120_000;
  while (true) {
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(3000) });
      return { status: response.status, body: await response.text() };
    } catch (error) {
      if (Date.now() >= deadline) {
        throw new Error(`Timed out waiting for ${url}`, { cause: error });
      }
      await delay(500);
    }
  }
}

const [page, api] = await Promise.all([
  waitForServer(frontend),
  waitForServer(`${backend}/openapi.json`),
]);
assert.equal(page.status, 200);
assert.match(page.body, /<div id="root">/);
assert.equal(api.status, 200);
assert.ok(JSON.parse(api.body).paths["/chatkit"].post);

// Listing a fresh session exercises the Vite proxy without calling OpenAI.
const response = await fetch(`${frontend}/chatkit`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ type: "threads.list", params: {} }),
  signal: AbortSignal.timeout(5000),
});
assert.equal(response.status, 200);
assert.match(response.headers.get("set-cookie") ?? "", /chatkit_session=/);
assert.deepEqual((await response.json()).data, []);
