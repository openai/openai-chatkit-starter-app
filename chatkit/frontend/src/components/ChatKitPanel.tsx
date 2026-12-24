import { useEffect, useState } from "react";
import { ChatKit, useChatKit, type ColorScheme } from "@openai/chatkit-react";
import { History, Moon, SquarePen, Sun } from "lucide-react";
import { CHATKIT_API_DOMAIN_KEY, CHATKIT_API_URL } from "../lib/config";
import { Welcome } from "./Welcome";

function initialTheme(): ColorScheme {
  try {
    const choice = localStorage.getItem("chatkit-theme");
    if (choice === "light" || choice === "dark") return choice;
  } catch {
    // Sandboxed frames can deny access to localStorage itself.
  }
  return window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

export function ChatKitPanel() {
  const [theme, setTheme] = useState(initialTheme);
  const [status, setStatus] = useState<"loading" | "ready" | "failed">(
    "loading",
  );
  const [unavailable, setUnavailable] = useState(false);
  const [inThread, setInThread] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const isDark = theme === "dark";
  const welcome = !inThread && !historyOpen;
  const ready = status === "ready";

  const chatkit = useChatKit({
    api: {
      url: CHATKIT_API_URL,
      domainKey: CHATKIT_API_DOMAIN_KEY,
      // The initial request can fail before the conversation is visible.
      async fetch(input, init) {
        try {
          const response = await window.fetch(input, init);
          setUnavailable(!response.ok);
          return response;
        } catch (error) {
          if (!init?.signal?.aborted) setUnavailable(true);
          throw error;
        }
      },
    },
    theme: {
      colorScheme: theme,
      color: { accent: { primary: isDark ? "#94a6ff" : "#3956f5", level: 2 } },
    },
    header: { enabled: false },
    composer: { placeholder: "Ask anything" },
    threadItemActions: { feedback: false },
    onReady: () => setStatus("ready"),
    onError: ({ error }) => {
      console.error(error);
      if (!ready) setStatus("failed");
    },
    onThreadChange: ({ threadId }) => setInThread(threadId !== null),
    onHistoryOpen: () => setHistoryOpen(true),
    onHistoryClose: () => setHistoryOpen(false),
  });

  // The welcome input unmounts on the first send. Leave focus alone if the
  // user already moved to another control while the thread was opening.
  useEffect(() => {
    if (inThread && document.activeElement === document.body) {
      void chatkit.focusComposer();
    }
  }, [inThread, chatkit]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    if (status !== "loading") return;
    const timer = window.setTimeout(() => setStatus("failed"), 15000);
    return () => window.clearTimeout(timer);
  }, [status]);

  function toggleTheme() {
    const next = isDark ? "light" : "dark";
    setTheme(next);
    try {
      localStorage.setItem("chatkit-theme", next);
    } catch {
      // Keep the selection in React state when storage is blocked or full.
    }
  }

  return (
    <>
      <header>
        <div className="brand">
          <img src="/mark.svg" width="32" height="32" alt="" />
          ChatKit
        </div>
        <nav aria-label="Chat controls">
          {inThread && !historyOpen && (
            <button
              type="button"
              aria-label="New chat"
              onClick={() => void chatkit.setThreadId(null)}
            >
              <SquarePen /> <span>New chat</span>
            </button>
          )}
          <button
            type="button"
            disabled={!ready}
            aria-pressed={historyOpen}
            onClick={() =>
              void (historyOpen ? chatkit.hideHistory() : chatkit.showHistory())
            }
          >
            <History /> History
          </button>
          <button
            type="button"
            className="theme"
            aria-label={isDark ? "Use light theme" : "Use dark theme"}
            onClick={toggleTheme}
          >
            {isDark ? <Sun /> : <Moon />}
          </button>
        </nav>
      </header>
      <main>
        {!inThread && (
          <Welcome
            hidden={historyOpen}
            unavailable={unavailable}
            ready={ready}
            onSend={(text) =>
              chatkit.sendUserMessage({ text, newThread: true })
            }
          />
        )}
        {status === "failed" && (
          <p role="alert">
            ChatKit couldn’t load. Check your connection and domain key, then{" "}
            <a href={window.location.href}>reload</a>.
          </p>
        )}
        <ChatKit control={chatkit.control} className="chat" hidden={welcome} />
      </main>
    </>
  );
}
