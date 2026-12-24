import type { OpenAIChatKit } from "@openai/chatkit-react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { ChatKitPanel } from "./ChatKitPanel";

// Keep the React integration and replace only the web component loaded from the CDN.
class TestChatKit extends HTMLElement {
  setOptions = vi.fn<OpenAIChatKit["setOptions"]>();
  sendUserMessage = vi
    .fn<OpenAIChatKit["sendUserMessage"]>()
    .mockResolvedValue(undefined);
  focusComposer = vi
    .fn<OpenAIChatKit["focusComposer"]>()
    .mockResolvedValue(undefined);
  setThreadId = vi
    .fn<OpenAIChatKit["setThreadId"]>()
    .mockResolvedValue(undefined);

  changeThread(threadId: string | null) {
    fireEvent(
      this,
      new CustomEvent("chatkit.thread.change", { detail: { threadId } }),
    );
  }
}

customElements.define("openai-chatkit", TestChatKit);
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});

function setup() {
  const user = userEvent.setup();
  const { container } = render(<ChatKitPanel />);
  const chat = container.querySelector("openai-chatkit");
  if (!(chat instanceof TestChatKit)) throw new Error("ChatKit did not mount");
  const message = screen.getByRole("textbox", { name: "Message" });
  const send = screen.getByRole("button", { name: "Send message" });
  return { user, chat, message, send };
}

it("uses the system theme and keeps the composer usable when storage is blocked", async () => {
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  vi.spyOn(media, "matches", "get").mockReturnValue(true);
  vi.spyOn(window, "matchMedia").mockReturnValue(media);
  vi.spyOn(window, "localStorage", "get").mockImplementation(() => {
    throw new DOMException("Storage blocked", "SecurityError");
  });

  const { user, message } = setup();
  expect(document.documentElement.dataset.theme).toBe("dark");
  await user.keyboard("Hello");
  expect(message).toHaveProperty("value", "Hello");
  await user.click(screen.getByRole("button", { name: "Use light theme" }));
  expect(document.documentElement.dataset.theme).toBe("light");
});

it("keeps the new theme in memory when the storage quota is full", async ({
  onTestFinished,
}) => {
  const onError = vi.fn();
  window.addEventListener("error", onError);
  onTestFinished(() => window.removeEventListener("error", onError));
  const setItem = vi.fn(() => {
    throw new DOMException("Storage full", "QuotaExceededError");
  });
  vi.stubGlobal("localStorage", { getItem: () => "light", setItem });
  const { user } = setup();
  await user.click(screen.getByRole("button", { name: "Use dark theme" }));
  expect(document.documentElement.dataset.theme).toBe("dark");
  expect(setItem).toHaveBeenCalledWith("chatkit-theme", "dark");
  expect(onError).not.toHaveBeenCalled();
});

it("restores a saved theme and persists the next choice", async () => {
  localStorage.setItem("chatkit-theme", "dark");
  const { user } = setup();
  expect(document.documentElement.dataset.theme).toBe("dark");
  await user.click(screen.getByRole("button", { name: "Use light theme" }));
  expect(localStorage.getItem("chatkit-theme")).toBe("light");
});

it.each(["Enter", "Send button"])(
  "keeps typing focus across %s and New chat",
  async (method) => {
    const { user, chat, message, send } = setup();
    expect(document.activeElement).toBe(message);
    await user.keyboard("  Hello  ");
    expect(send.hasAttribute("disabled")).toBe(true);
    fireEvent(chat, new CustomEvent("chatkit.ready"));
    if (method === "Enter") await user.keyboard("{Enter}");
    else await user.click(send);

    expect(chat.sendUserMessage).toHaveBeenCalledExactlyOnceWith({
      text: "Hello",
      newThread: true,
    });
    chat.changeThread("thread_1");
    expect(chat.focusComposer).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "New chat" }));
    expect(chat.setThreadId).toHaveBeenCalledWith(null);
    chat.changeThread(null);
    const next = screen.getByRole("textbox", { name: "Message" });
    expect(document.activeElement).toBe(next);
    expect(next).toHaveProperty("value", "");
  },
);

it.each([
  { text: "中文", isComposing: true, keyCode: 13 },
  { text: "日本語", isComposing: false, keyCode: 229 },
])(
  "lets the IME confirm $text before Enter sends",
  async ({ text, ...key }) => {
    const { user, chat, message } = setup();
    fireEvent(chat, new CustomEvent("chatkit.ready"));
    fireEvent.compositionStart(message);
    fireEvent.input(message, { target: { value: text } });
    if (!key.isComposing) fireEvent.compositionEnd(message, { data: text });
    const allowed = fireEvent.keyDown(message, { key: "Enter", ...key });
    if (key.isComposing) fireEvent.compositionEnd(message, { data: text });

    expect(chat.sendUserMessage).not.toHaveBeenCalled();
    expect(allowed).toBe(true);
    expect(document.activeElement).toBe(message);
    expect(message).toHaveProperty("value", text);
    await user.keyboard("{Enter}");
    expect(chat.sendUserMessage).toHaveBeenCalledExactlyOnceWith({
      text,
      newThread: true,
    });
  },
);

it("leaves focus on another control while a thread opens", async () => {
  const { user, chat } = setup();
  fireEvent(chat, new CustomEvent("chatkit.ready"));
  await user.keyboard("Hello{Enter}");
  const history = screen.getByRole("button", { name: "History" });
  history.focus();
  chat.changeThread("thread_1");
  expect(chat.focusComposer).not.toHaveBeenCalled();
  expect(document.activeElement).toBe(history);
});

it("lets the user edit the TypeScript prompt before sending", async () => {
  const { user, chat, message } = setup();
  fireEvent(chat, new CustomEvent("chatkit.ready"));
  await user.click(screen.getByRole("button", { name: "Code" }));
  expect(document.activeElement).toBe(message);
  await user.keyboard("{End}{Shift>}{Enter}{/Shift}Show seconds.");
  expect(chat.sendUserMessage).not.toHaveBeenCalled();
  await user.keyboard("{Enter}");
  expect(chat.sendUserMessage).toHaveBeenCalledWith({
    text: expect.stringMatching(
      /clock.*TypeScript 7.*ES modules\.\nShow seconds\.$/,
    ),
    newThread: true,
  });
});

it("preserves the draft so a failed send can be retried", async () => {
  const { user, chat, message, send } = setup();
  fireEvent(chat, new CustomEvent("chatkit.ready"));
  chat.sendUserMessage.mockRejectedValueOnce(new Error("Offline"));
  await user.keyboard("Try again{Enter}");
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(message).toHaveProperty("value", "Try again");
  await user.click(send);
  expect(chat.sendUserMessage).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole("alert")).toBeNull();
});
