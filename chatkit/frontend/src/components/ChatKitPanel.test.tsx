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
afterEach(cleanup);

function setup() {
  const user = userEvent.setup();
  const { container } = render(<ChatKitPanel />);
  const chat = container.querySelector("openai-chatkit");
  if (!(chat instanceof TestChatKit)) throw new Error("ChatKit did not mount");
  const message = screen.getByRole("textbox", { name: "Message" });
  const send = screen.getByRole("button", { name: "Send message" });
  return { user, chat, message, send };
}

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
